"""Measure one synthetic, warm cloud inference without creating stored records."""
from datetime import datetime, timezone
import json
import shlex

from deploy import ROOT, inventory, refresh, ssh, ssh_config


def main():
    ssh_config(refresh(inventory()))
    code = '''import json,sys
sys.path.insert(0,"/opt/beforesubmit/backend")
from app.config import Settings
from app.model import extract_requirements
instructions="Submit a PDF report. Include an architecture diagram. Record a five-minute demonstration video."
items,metadata=extract_requirements("AWS synthetic measurement",instructions,Settings())
print(json.dumps({"instructions":instructions,"items":[{"text":item["text"],"source":item["source"]} for item in items],"generation":metadata}))
'''
    result = ssh("app", "sudo -u beforesubmit /opt/beforesubmit/venv/bin/python -c " + shlex.quote(code), capture_output=True)
    measurement = json.loads(result.stdout)
    measurement["measured_at"] = datetime.now(timezone.utc).isoformat()
    measurement["method"] = "Second synthetic request after full cloud workflow verification; application model client on private API instance; no checklist stored."
    output = ROOT / "docs/AWS_MODEL_MEASUREMENT.json"
    output.write_text(json.dumps(measurement, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(measurement, indent=2))


if __name__ == "__main__":
    main()
