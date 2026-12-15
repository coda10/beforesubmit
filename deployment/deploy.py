"""CLI deployment for one tracked coursework stack. Never reads AWS key values.

Run with the project's Python environment. Commands: prepare, launch, install,
status, delete. Delete requires --confirm-delete and an existing saved stack ID.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import time
import urllib.request

from build_template import build

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "deployment" / "state"
PROFILE = "beforesubmit-iam"
REGION = "us-east-2"
STACK = "beforesubmit-final"
AWS = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Amazon/AWSCLIV2/aws.exe"
if not AWS.exists():
    AWS = Path("aws")
STATE.mkdir(exist_ok=True)


def run(args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, text=True, **kwargs)


def aws(service, action, *args):
    result = subprocess.run([str(AWS), service, action, *map(str, args), "--profile", PROFILE, "--region", REGION, "--output", "json", "--no-cli-pager"], text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout) if result.stdout.strip() else {}


def save(name, data):
    (STATE / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def inventory():
    path = STATE / "inventory.json"
    if not path.exists():
        raise RuntimeError("No saved deployment inventory. Launch first.")
    data = json.loads(path.read_text())
    identity = aws("sts", "get-caller-identity")
    if identity["Account"] != data["account"] or data["region"] != REGION:
        raise RuntimeError("Saved deployment account or region does not match the current profile.")
    return data


def prepare():
    template = ROOT / "deployment/aws-template.json"
    template.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    node_dir = Path(sys.executable).parent
    env = dict(os.environ, PATH=str(node_dir) + os.pathsep + os.environ.get("PATH", ""))
    npm = node_dir / "npm.cmd"
    run([npm, "--prefix", ROOT / "frontend", "run", "build"], env=env, shell=os.name == "nt")
    with tarfile.open(STATE / "beforesubmit-static.tar.gz", "w:gz") as archive:
        for file in (ROOT / "frontend/dist").rglob("*"):
            if file.is_file():
                archive.add(file, arcname=file.relative_to(ROOT / "frontend/dist"))
    with tarfile.open(STATE / "beforesubmit-app.tar.gz", "w:gz") as archive:
        for file in (ROOT / "backend/app").rglob("*.py"):
            archive.add(file, arcname=file.relative_to(ROOT))
        archive.add(ROOT / "backend/requirements.txt", arcname="backend/requirements.txt")
    for name in ["beforesubmit-static.tar.gz", "beforesubmit-app.tar.gz"]:
        with tarfile.open(STATE / name) as archive:
            if any(".env" in member.name or ".." in Path(member.name).parts for member in archive):
                raise RuntimeError("Unsafe bundle contents.")
    print("Production build and credential-free deployment bundles prepared.", flush=True)


def refresh(data):
    stack = aws("cloudformation", "describe-stacks", "--stack-name", data["stack_id"])["Stacks"][0]
    data["status"] = stack["StackStatus"]
    data["outputs"] = {item["OutputKey"]: item["OutputValue"] for item in stack.get("Outputs", [])}
    save("inventory.json", data)
    return data


def wait_stack(data):
    for _ in range(180):
        data = refresh(data)
        status = data["status"]
        if status == "CREATE_COMPLETE":
            resources = aws("cloudformation", "list-stack-resources", "--stack-name", data["stack_id"])
            save("resources.json", resources)
            print("Assignment infrastructure created.", flush=True)
            return data
        if "IN_PROGRESS" not in status:
            events = aws("cloudformation", "describe-stack-events", "--stack-name", data["stack_id"])
            save("stack-events.json", events)
            failures = [f"{e['LogicalResourceId']}: {e.get('ResourceStatusReason', '').split('Encoded authorization failure message:')[0]}" for e in events["StackEvents"] if e["ResourceStatus"].endswith("FAILED")]
            raise RuntimeError("Stack did not complete: " + status + "\n" + "\n".join(failures[:8]))
        print("Stack:", status, flush=True)
        time.sleep(10)
    raise RuntimeError("Stack is still creating; inspect status before retrying.")


def launch():
    if (STATE / "inventory.json").exists():
        data = refresh(inventory())
        if data.get("deleted"):
            raise RuntimeError("Previous deployment was deleted. Archive its inventory explicitly before a new launch.")
        if data["status"] == "ROLLBACK_COMPLETE":
            failed_stack = aws("cloudformation", "describe-stacks", "--stack-name", data["stack_id"])["Stacks"][0]
            if {tag["Key"]: tag["Value"] for tag in failed_stack.get("Tags", [])}.get("Project") != "beforesubmit":
                raise RuntimeError("Failed stack project tag mismatch.")
            # A failed initial creation never reached application installation.
            # Archive its identity; remove only that rolled-back stack record.
            print("Removing rolled-back initial stack record before retry.", flush=True)
            aws("cloudformation", "delete-stack", "--stack-name", data["stack_id"])
            for _ in range(60):
                failed_stack = aws("cloudformation", "describe-stacks", "--stack-name", data["stack_id"])["Stacks"][0]
                if failed_stack["StackStatus"] == "DELETE_COMPLETE":
                    break
                time.sleep(5)
            else:
                raise RuntimeError("Failed stack record is still deleting.")
            save("failed-initial-stack-" + str(int(time.time())) + ".json", data)
            (STATE / "inventory.json").unlink()
        else:
            return wait_stack(data)
    # Validate authorization/template before generating a key or creating resources.
    aws("cloudformation", "validate-template", "--template-body", "file://" + str(ROOT / "deployment/aws-template.json"))
    identity = aws("sts", "get-caller-identity")
    key = STATE / "beforesubmit-ed25519"
    if not key.exists():
        run(["ssh-keygen", "-t", "ed25519", "-f", key, "-N", "", "-C", "beforesubmit-coursework"], capture_output=True)
    public_key = (STATE / "beforesubmit-ed25519.pub").read_text().strip()
    existing_keys = aws("ec2", "describe-key-pairs", "--filters", "Name=key-name,Values=beforesubmit-final", "--include-public-key")["KeyPairs"]
    if existing_keys:
        key_info = existing_keys[0]
        if {tag["Key"]: tag["Value"] for tag in key_info.get("Tags", [])}.get("Project") != "beforesubmit" or key_info.get("PublicKey", "").split()[:2] != public_key.split()[:2]:
            raise RuntimeError("Existing deployment key does not match this assignment's key/tag.")
    else:
        key_info = aws("ec2", "import-key-pair", "--key-name", "beforesubmit-final", "--public-key-material", "fileb://" + str(STATE / "beforesubmit-ed25519.pub"), "--tag-specifications", "ResourceType=key-pair,Tags=[{Key=Project,Value=beforesubmit},{Key=Name,Value=beforesubmit-ssh}]")
    save("key-pair.json", {"name": "beforesubmit-final", "id": key_info["KeyPairId"]})
    with urllib.request.urlopen("https://checkip.amazonaws.com", timeout=20) as response:
        operator_ip = response.read().decode().strip()
    import ipaddress
    ipaddress.IPv4Address(operator_ip)
    images = aws("ec2", "describe-images", "--owners", "099720109477", "--filters", "Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*", "Name=state,Values=available")["Images"]
    image = max(images, key=lambda item: item["CreationDate"])["ImageId"]
    parameters = [{"ParameterKey": key, "ParameterValue": value} for key, value in {
        "ImageId": image, "AvailabilityZone": "us-east-2a", "OperatorCidr": operator_ip + "/32", "SshKeyName": "beforesubmit-final",
    }.items()]
    save("parameters.json", parameters)
    created = aws("cloudformation", "create-stack", "--stack-name", STACK, "--template-body", "file://" + str(ROOT / "deployment/aws-template.json"), "--parameters", "file://" + str(STATE / "parameters.json"), "--tags", "Key=Project,Value=beforesubmit", "--timeout-in-minutes", "30", "--on-failure", "ROLLBACK")
    data = {"stack_id": created["StackId"], "account": identity["Account"], "region": REGION, "created_at": datetime.now(timezone.utc).isoformat(), "image_id": image, "operator_cidr": operator_ip + "/32", "ssh_key_pair_id": key_info["KeyPairId"], "storage": "Encrypted root volumes; DeleteOnTermination=true; no retained snapshots", "delete_only_when_user_requests": True}
    save("inventory.json", data)
    return wait_stack(data)


def ssh_config(data):
    values = data["outputs"]
    key = (STATE / "beforesubmit-ed25519").as_posix()
    hosts = (STATE / "known_hosts").as_posix()
    config = f'''Host *
  User ubuntu
  IdentityFile "{key}"
  IdentitiesOnly yes
  UserKnownHostsFile "{hosts}"
  StrictHostKeyChecking accept-new
  BatchMode yes
  ConnectTimeout 10
  ServerAliveInterval 15
Host proxy
  HostName {values["ProxyIp"]}
Host app
  HostName {values["AppPrivateIp"]}
  ProxyJump proxy
Host model
  HostName {values["ModelPrivateIp"]}
  ProxyJump proxy
'''
    (STATE / "ssh_config").write_text(config, encoding="utf-8")


def ssh(host, command, **kwargs):
    # Windows OpenSSH's implicit ProxyJump command does not quote an absolute
    # -F path containing spaces. A relative config in a fixed cwd avoids that.
    return run(["ssh", "-F", "ssh_config", host, command], cwd=STATE, **kwargs)


def copy(file, host):
    run(["scp", "-F", "ssh_config", file, f"{host}:/home/ubuntu/{Path(file).name}"], cwd=STATE)


def wait_boot(host):
    for _ in range(150):
        result = subprocess.run(["ssh", "-F", "ssh_config", host, "test -f /var/lib/beforesubmit-bootstrap-ready"], cwd=STATE, capture_output=True)
        if result.returncode == 0:
            print(host, "bootstrap ready.", flush=True)
            return
        time.sleep(10)
    raise RuntimeError(f"{host} bootstrap not ready. Inspect cloud-init logs.")


def migrate_admin():
    sys.path.insert(0, str(ROOT / "backend"))
    from bson import json_util
    from app.config import Settings
    from app.database import connect
    settings = Settings()
    with connect(settings) as client:
        database = client[settings.mongodb_database]
        admins = list(database.users.find({"role": "admin"}))
    if len(admins) != 1:
        raise RuntimeError("Expected exactly one source administrator.")
    admin = {key: admins[0][key] for key in ["_id", "username", "password_hash", "role", "created_at"]}
    code = '''import sys,hmac
from bson import json_util
from pymongo import MongoClient
sys.path.insert(0,"/opt/beforesubmit/backend")
from app.database import ensure_indexes
db=MongoClient("mongodb://127.0.0.1:27017")["beforesubmit"]
ensure_indexes(db)
admin=json_util.loads(sys.stdin.read())
old=db.users.find_one({"role":"admin"})
if old:
 assert old["username"]==admin["username"] and hmac.compare_digest(old["password_hash"],admin["password_hash"]),"Conflicting administrator"
else:
 db.users.insert_one(admin)
verified=db.users.find_one({"_id":admin["_id"]})
assert verified["role"]=="admin" and hmac.compare_digest(verified["password_hash"],admin["password_hash"])
assert db.users.count_documents({"role":"admin"})==1
print("Administrator copied and verified; same username and password.")
'''
    ssh("app", "sudo /opt/beforesubmit/venv/bin/python -c " + shlex.quote(code), input=json_util.dumps(admin))


def install():
    data = refresh(inventory())
    if data["status"] != "CREATE_COMPLETE":
        raise RuntimeError("Infrastructure is not ready: " + data["status"])
    ssh_config(data)
    domain = "beforesubmit." + data["outputs"]["ProxyIp"] + ".sslip.io"
    data["url"] = "https://" + domain
    save("inventory.json", data)
    wait_boot("proxy")
    copy(STATE / "beforesubmit-static.tar.gz", "proxy")
    copy(ROOT / "deployment/install-proxy.sh", "proxy")
    wait_boot("app")
    copy(STATE / "beforesubmit-app.tar.gz", "app")
    copy(ROOT / "deployment/install-app.sh", "app")
    ssh("app", "sudo bash /home/ubuntu/install-app.sh " + shlex.quote(domain))
    migrate_admin()
    ssh("proxy", "sudo bash /home/ubuntu/install-proxy.sh " + shlex.quote(domain))
    print("Website:", data["url"], flush=True)
    wait_boot("model")
    copy(ROOT / "deployment/install-model.sh", "model")
    try:
        model_command = json.loads(ssh("model", "sudo docker inspect --format '{{json .Config.Cmd}}' beforesubmit-model", capture_output=True).stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        model_command = []
    if "Qwen/Qwen3-0.6B" not in model_command or "c1899de289a04d12100db370d81485cdf75e47ca" not in model_command or "--no-enable-log-requests" not in model_command:
        ssh("model", "sudo bash /home/ubuntu/install-model.sh")
    print("Waiting for real vLLM model health...", flush=True)
    ssh("app", "for attempt in $(seq 1 120); do if curl -fsS --max-time 5 http://10.74.2.20:8001/health >/dev/null 2>&1; then exit 0; fi; sleep 10; done; exit 1")
    with urllib.request.urlopen(data["url"] + "/api/health", timeout=20) as response:
        health = json.load(response)
    if health != {"status": "healthy", "database": "connected"}:
        raise RuntimeError("Application health did not pass.")
    print("HTTPS, private database and private real-model endpoint are ready.", flush=True)


def delete(confirm):
    if not confirm:
        raise RuntimeError("Deletion requires explicit user authorization and --confirm-delete.")
    data = inventory()
    stack = aws("cloudformation", "describe-stacks", "--stack-name", data["stack_id"])["Stacks"][0]
    if {tag["Key"]: tag["Value"] for tag in stack["Tags"]}.get("Project") != "beforesubmit":
        raise RuntimeError("Stack project tag does not match; refusing deletion.")
    resources = aws("cloudformation", "list-stack-resources", "--stack-name", data["stack_id"])
    save("resources-before-delete.json", resources)
    # Use the immutable saved stack ARN, never an account-wide resource search.
    aws("cloudformation", "delete-stack", "--stack-name", data["stack_id"])
    print("Assignment-only stack deletion started.", flush=True)
    for _ in range(120):
        status = aws("cloudformation", "describe-stacks", "--stack-name", data["stack_id"])["Stacks"][0]["StackStatus"]
        if status == "DELETE_COMPLETE":
            break
        if status == "DELETE_FAILED":
            save("delete-events.json", aws("cloudformation", "describe-stack-events", "--stack-name", data["stack_id"]))
            raise RuntimeError("Deletion failed. Inspect recorded stack events; do not delete unrelated resources.")
        print("Stack:", status, flush=True)
        time.sleep(10)
    else:
        raise RuntimeError("Deletion is still running; cleanup has not been verified.")
    if data.get("ssh_key_pair_id"):
        keys = aws("ec2", "describe-key-pairs", "--filters", "Name=key-pair-id,Values=" + data["ssh_key_pair_id"])["KeyPairs"]
        if keys:
            if {tag["Key"]: tag["Value"] for tag in keys[0].get("Tags", [])}.get("Project") != "beforesubmit":
                raise RuntimeError("Saved SSH key's assignment tag changed; manual review required.")
            aws("ec2", "delete-key-pair", "--key-pair-id", data["ssh_key_pair_id"])
    filters = ["--filters", "Name=tag:Project,Values=beforesubmit"]
    remaining = {}
    for action, field in [("describe-volumes", "Volumes"), ("describe-addresses", "Addresses"), ("describe-vpcs", "Vpcs")]:
        values = aws("ec2", action, *filters)[field]
        remaining[field] = len(values)
    remaining["Snapshots"] = len(aws("ec2", "describe-snapshots", "--owner-ids", "self", *filters)["Snapshots"])
    instances = aws("ec2", "describe-instances", *filters)["Reservations"]
    remaining["UnterminatedInstances"] = sum(instance["State"]["Name"] != "terminated" for reservation in instances for instance in reservation["Instances"])
    save("cleanup-verification.json", {"checked_at": datetime.now(timezone.utc).isoformat(), "remaining": remaining})
    if any(remaining.values()):
        raise RuntimeError("Stack deleted but tagged leftovers remain. Inspect cleanup-verification.json before declaring cleanup complete.")
    data["deleted"] = True
    data["status"] = "DELETE_COMPLETE"
    save("inventory.json", data)
    print("Stack deletion verified: no project-tagged instances, volumes, addresses, snapshots or VPCs remain. Existing development databases and other projects were not deleted.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "launch", "install", "status", "delete"])
    parser.add_argument("--confirm-delete", action="store_true")
    args = parser.parse_args()
    if args.command == "prepare": prepare()
    elif args.command == "launch": launch()
    elif args.command == "install": install()
    elif args.command == "status": print(json.dumps(refresh(inventory()), indent=2))
    else: delete(args.confirm_delete)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
