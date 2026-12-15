"""Exercise the actual cloud CLI against one fresh disposable database."""
import json
import shlex

from deploy import ROOT, inventory, refresh, ssh, ssh_config


def main():
    ssh_config(refresh(inventory()))
    code = '''import os,sys,json,secrets,subprocess
from uuid import uuid4
from pymongo import MongoClient
from pwdlib import PasswordHash
os.chdir("/opt/beforesubmit/backend")
client=MongoClient("mongodb://127.0.0.1:27017")
name="beforesubmit_setupcheck_"+uuid4().hex
assert name not in client.list_database_names()
production_count=client["beforesubmit"].users.count_documents({"role":"admin"})
password=secrets.token_urlsafe(24)
env=dict(os.environ,MONGODB_URI="mongodb://127.0.0.1:27017",MONGODB_DATABASE=name)
try:
 first=subprocess.run([sys.executable,"-m","app.cli","create-admin"],input="setup_check\\n"+password+"\\n"+password+"\\n",text=True,capture_output=True,env=env,timeout=30)
 assert first.returncode==0,"Initial CLI creation failed"
 account=client[name].users.find_one({"role":"admin"})
 assert account and account["username"]=="setup_check"
 assert account["password_hash"].startswith("$argon2id$") and PasswordHash.recommended().verify(password,account["password_hash"])
 second=subprocess.run([sys.executable,"-m","app.cli","create-admin"],input="",text=True,capture_output=True,env=env,timeout=30)
 assert second.returncode==0 and "already exists" in second.stdout
 assert client[name].users.count_documents({"role":"admin"})==1
 assert client["beforesubmit"].users.count_documents({"role":"admin"})==production_count
 result={"status":"passed","method":"Actual python -m app.cli create-admin subprocess on private AWS app host, fresh disposable database; generated password supplied through captured stdin; no password recorded.","checks":["Fresh cloud CLI prompts and creates administrator","Password stored as verified Argon2id hash","Second invocation exits without another admin or further input","Production administrator remains unchanged"]}
finally:
 assert name.startswith("beforesubmit_setupcheck_") and name!="beforesubmit"
 client.drop_database(name)
 result["disposable_database_removed"]=name not in client.list_database_names()
print(json.dumps(result))
'''
    result = ssh("app", "sudo /opt/beforesubmit/venv/bin/python -c " + shlex.quote(code), capture_output=True)
    record = json.loads(result.stdout)
    (ROOT / "docs/AWS_ADMIN_SETUP_VERIFICATION.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
