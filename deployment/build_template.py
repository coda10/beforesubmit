"""Build the assignment-only CloudFormation template using the standard library."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def ref(name):
    return {"Ref": name}


def tags(name):
    return [{"Key": "Project", "Value": "beforesubmit"}, {"Key": "Name", "Value": f"beforesubmit-{name}"}]


def build():
    resources = {}

    def add(name, kind, properties, **extras):
        resources[name] = {"Type": f"AWS::EC2::{kind}", "Properties": properties, **extras}

    add("Vpc", "VPC", {"CidrBlock": "10.74.0.0/16", "EnableDnsSupport": True, "EnableDnsHostnames": True, "Tags": tags("vpc")})
    add("Gateway", "InternetGateway", {"Tags": tags("gateway")})
    add("GatewayAttachment", "VPCGatewayAttachment", {"VpcId": ref("Vpc"), "InternetGatewayId": ref("Gateway")})
    for name, cidr in [("Public", "10.74.1.0/24"), ("Private", "10.74.2.0/24")]:
        add(f"{name}Subnet", "Subnet", {"VpcId": ref("Vpc"), "CidrBlock": cidr, "AvailabilityZone": ref("AvailabilityZone"), "MapPublicIpOnLaunch": name == "Public", "Tags": tags(name.lower())})
        add(f"{name}Routes", "RouteTable", {"VpcId": ref("Vpc"), "Tags": tags(f"{name.lower()}-routes")})
        add(f"{name}Association", "SubnetRouteTableAssociation", {"SubnetId": ref(f"{name}Subnet"), "RouteTableId": ref(f"{name}Routes")})
    add("InternetRoute", "Route", {"RouteTableId": ref("PublicRoutes"), "DestinationCidrBlock": "0.0.0.0/0", "GatewayId": ref("Gateway")}, DependsOn="GatewayAttachment")
    add("DeploymentKey", "KeyPair", {"KeyName": "beforesubmit-final", "PublicKeyMaterial": ref("SshPublicKey"), "Tags": tags("ssh")})
    add("ProxyGroup", "SecurityGroup", {"GroupDescription": "Assignment public HTTPS, restricted operator SSH, private egress relay", "VpcId": ref("Vpc"), "Tags": tags("proxy"), "SecurityGroupIngress": [
        {"IpProtocol": "tcp", "FromPort": 22, "ToPort": 22, "CidrIp": ref("OperatorCidr")},
        {"IpProtocol": "tcp", "FromPort": 80, "ToPort": 80, "CidrIp": "0.0.0.0/0"},
        {"IpProtocol": "tcp", "FromPort": 443, "ToPort": 443, "CidrIp": "0.0.0.0/0"},
    ]})
    add("AppGroup", "SecurityGroup", {"GroupDescription": "Application access only through assignment proxy", "VpcId": ref("Vpc"), "Tags": tags("app"), "SecurityGroupIngress": [
        {"IpProtocol": "tcp", "FromPort": port, "ToPort": port, "SourceSecurityGroupId": ref("ProxyGroup")} for port in [22, 8000]
    ]})
    add("ModelGroup", "SecurityGroup", {"GroupDescription": "Model API only from app; SSH only through proxy", "VpcId": ref("Vpc"), "Tags": tags("model"), "SecurityGroupIngress": [
        {"IpProtocol": "tcp", "FromPort": 22, "ToPort": 22, "SourceSecurityGroupId": ref("ProxyGroup")},
        {"IpProtocol": "tcp", "FromPort": 8001, "ToPort": 8001, "SourceSecurityGroupId": ref("AppGroup")},
    ]})

    common = """#!/bin/bash
set -euxo pipefail
export DEBIAN_FRONTEND=noninteractive
export NEEDRESTART_MODE=a
for attempt in $(seq 1 90); do
  if timeout 5 bash -c '</dev/tcp/archive.ubuntu.com/80'; then break; fi
  sleep 5
done
apt-get -o Acquire::Retries=10 update
"""
    proxy = common + """apt-get -o Acquire::Retries=10 install -y nginx certbot python3-certbot-nginx iptables
echo 'net.ipv4.ip_forward=1' > /etc/sysctl.d/99-beforesubmit.conf
sysctl --system
cat > /usr/local/sbin/beforesubmit-egress <<'SH'
#!/bin/sh
iptables -t nat -C POSTROUTING -s 10.74.2.0/24 -j MASQUERADE 2>/dev/null || iptables -t nat -A POSTROUTING -s 10.74.2.0/24 -j MASQUERADE
iptables -C FORWARD -s 10.74.2.0/24 -j ACCEPT 2>/dev/null || iptables -A FORWARD -s 10.74.2.0/24 -j ACCEPT
iptables -C FORWARD -d 10.74.2.0/24 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || iptables -A FORWARD -d 10.74.2.0/24 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
SH
chmod 755 /usr/local/sbin/beforesubmit-egress
cat > /etc/systemd/system/beforesubmit-egress.service <<'UNIT'
[Unit]
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/beforesubmit-egress
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
UNIT
systemctl enable --now beforesubmit-egress nginx
touch /var/lib/beforesubmit-bootstrap-ready
"""
    app = common + """apt-get -o Acquire::Retries=10 install -y python3-venv python3-pip docker.io curl
systemctl enable --now docker
install -d -m 755 /opt/beforesubmit /var/lib/beforesubmit/mongo
docker run -d --name beforesubmit-mongo --restart unless-stopped -p 127.0.0.1:27017:27017 -v /var/lib/beforesubmit/mongo:/data/db mongo:8.0
python3 -m venv /opt/beforesubmit/venv
touch /var/lib/beforesubmit-bootstrap-ready
"""
    model = common + """apt-get -o Acquire::Retries=10 install -y docker.io curl
systemctl enable --now docker
fallocate -l 4G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
install -d /var/lib/beforesubmit/model-cache
docker run -d --name beforesubmit-model --restart unless-stopped --shm-size=1g -p 8001:8001 \
  -e VLLM_CPU_KVCACHE_SPACE=1 -e OMP_NUM_THREADS=2 -e VLLM_CPU_OMP_THREADS_BIND=auto \
  -e HF_HUB_DISABLE_TELEMETRY=1 -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
  -v /var/lib/beforesubmit/model-cache:/root/.cache/huggingface \
  vllm/vllm-openai-cpu:v0.21.0-x86_64@sha256:eb680690f111f2b26316265716218f31ce0a0f83efdcac1821fc6caeed41baea \
  Qwen/Qwen2.5-1.5B-Instruct --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 \
  --served-model-name Qwen/Qwen2.5-1.5B-Instruct --host 0.0.0.0 --port 8001 \
  --dtype bfloat16 --max-model-len 8192 --max-num-seqs 1 --max-num-batched-tokens 512 \
  --enforce-eager --generation-config vllm --disable-log-requests
touch /var/lib/beforesubmit-bootstrap-ready
"""
    for name, instance_type, group, subnet, script, disk, private_ip in [
        ("Proxy", "t3.small", "ProxyGroup", "PublicSubnet", proxy, 12, "10.74.1.10"),
        ("App", "t3.small", "AppGroup", "PrivateSubnet", app, 16, "10.74.2.10"),
        ("Model", "m7i-flex.large", "ModelGroup", "PrivateSubnet", model, 40, "10.74.2.20"),
    ]:
        properties = {"ImageId": ref("ImageId"), "InstanceType": instance_type, "KeyName": ref("DeploymentKey"), "SubnetId": ref(subnet), "PrivateIpAddress": private_ip, "SecurityGroupIds": [ref(group)], "Tags": tags(name.lower()), "PropagateTagsToVolumeOnCreation": True, "MetadataOptions": {"HttpTokens": "required", "HttpEndpoint": "enabled"}, "BlockDeviceMappings": [{"DeviceName": "/dev/sda1", "Ebs": {"VolumeSize": disk, "VolumeType": "gp3", "Encrypted": True, "DeleteOnTermination": True}}], "UserData": {"Fn::Base64": script}}
        if name == "Proxy":
            properties["SourceDestCheck"] = False
        else:
            properties["SourceDestCheck"] = True
        add(name, "Instance", properties, DependsOn="InternetRoute" if name == "Proxy" else "PrivateEgress")
    add("PrivateEgress", "Route", {"RouteTableId": ref("PrivateRoutes"), "DestinationCidrBlock": "0.0.0.0/0", "InstanceId": ref("Proxy")})
    return {"AWSTemplateFormatVersion": "2010-09-09", "Description": "BeforeSubmit coursework: public proxy/egress, private API/MongoDB and private CPU vLLM. Delete stack only after marking.", "Parameters": {
        "ImageId": {"Type": "AWS::EC2::Image::Id"}, "AvailabilityZone": {"Type": "AWS::EC2::AvailabilityZone::Name", "Default": "us-east-2a"},
        "OperatorCidr": {"Type": "String", "AllowedPattern": r"\d+\.\d+\.\d+\.\d+/32"}, "SshPublicKey": {"Type": "String"},
    }, "Resources": resources, "Outputs": {
        "ProxyIp": {"Value": {"Fn::GetAtt": ["Proxy", "PublicIp"]}},
        "AppPrivateIp": {"Value": {"Fn::GetAtt": ["App", "PrivateIp"]}},
        "ModelPrivateIp": {"Value": {"Fn::GetAtt": ["Model", "PrivateIp"]}},
        "ProxyId": {"Value": ref("Proxy")}, "AppId": {"Value": ref("App")}, "ModelId": {"Value": ref("Model")},
        "VpcId": {"Value": ref("Vpc")},
    }}


if __name__ == "__main__":
    destination = ROOT / "aws-template.json"
    destination.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"Generated {destination.name}")
