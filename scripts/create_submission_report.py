"""Build the editable submission report from recorded, credential-free evidence.

Authoring dependencies: python-docx, reportlab and PyMuPDF. PDF export uses
Microsoft Word on the Windows task host; intermediate assets stay in tmp/.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
for folder in [ROOT / "tmp/report-deps", ROOT / "tmp/pdf-deps"]:
    if folder.exists():
        sys.path.insert(0, str(folder))

import pymupdf
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

OUT = ROOT / "output/documents"
TMP = ROOT / "tmp/submission-report"
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)
URL = "https://beforesubmit.3.16.203.8.sslip.io"
REPO = "https://github.com/coda10/beforesubmit"
final = json.loads((ROOT / "docs/AWS_SUBMISSION_VERIFICATION.json").read_text())
initial = json.loads((ROOT / "docs/AWS_WORKFLOW_MEASUREMENT.json").read_text())
warm = json.loads((ROOT / "docs/AWS_MODEL_MEASUREMENT.json").read_text())
setup = json.loads((ROOT / "docs/AWS_ADMIN_SETUP_VERIFICATION.json").read_text())
assert final["status"] == setup["status"] == "passed"
assert len(final["checks"]) == 33 and setup["disposable_database_removed"]


def diagram():
    pdfmetrics.registerFont(TTFont("TNR", r"C:\Windows\Fonts\times.ttf"))
    pdfmetrics.registerFont(TTFont("TNR-Bold", r"C:\Windows\Fonts\timesbd.ttf"))
    path = TMP / "architecture.pdf"
    c = canvas.Canvas(str(path), pagesize=(468, 242))
    c.setTitle("BeforeSubmit deployed AWS architecture")

    def box(x, y, w, h, lines, fill="#FFFFFF", bold=False, size=10):
        c.setStrokeColorRGB(.45, .45, .45)
        c.setFillColor(fill)
        c.roundRect(x, y, w, h, 3, fill=1, stroke=1)
        c.setFillColorRGB(.05, .05, .05)
        c.setFont("TNR-Bold" if bold else "TNR", size)
        top = y + h / 2 + (len(lines) - 1) * 6 - 3
        for i, line in enumerate(lines):
            c.drawCentredString(x + w / 2, top - i * 12, line)

    def arrow(points):
        c.setStrokeColorRGB(.12, .24, .34)
        c.setLineWidth(1.1)
        p = c.beginPath()
        p.moveTo(*points[0])
        for point in points[1:]:
            p.lineTo(*point)
        c.drawPath(p)
        x, y = points[-1]
        px, py = points[-2]
        h = c.beginPath()
        h.moveTo(x, y)
        if x != px:
            sign = 1 if x > px else -1
            h.lineTo(x - 5 * sign, y + 3)
            h.lineTo(x - 5 * sign, y - 3)
        else:
            sign = 1 if y > py else -1
            h.lineTo(x + 3, y - 5 * sign)
            h.lineTo(x - 3, y - 5 * sign)
        h.close()
        c.setFillColorRGB(.12, .24, .34)
        c.drawPath(h, fill=1, stroke=0)

    box(3, 4, 462, 185, [], "#F8F8F8")
    c.setFont("TNR-Bold", 10)
    c.drawString(192, 174, "Project VPC in Ohio (us-east-2)")
    box(15, 17, 151, 144, [], "#F0F3F5")
    box(179, 17, 273, 144, [], "#F4F4F4")
    c.setFont("TNR-Bold", 10)
    c.drawString(25, 146, "Public subnet")
    c.drawString(190, 146, "Private subnet")
    box(155, 207, 159, 28, ["Student browser"], bold=True)
    box(26, 78, 129, 57, ["Nginx and compiled React", "t3.small", "Public HTTPS 443 / HTTP 80"], size=9)
    box(191, 87, 116, 49, ["FastAPI", "t3.small", "Private API TCP 8000"], size=9.5)
    box(196, 30, 108, 37, ["MongoDB", "Loopback TCP 27017"], size=9.5)
    box(329, 70, 111, 66, ["vLLM 0.21.0", "Qwen3-0.6B", "m7i-flex.large", "Private TCP 8001"], size=9.5)
    arrow([(155, 221), (130, 221), (130, 135)])
    arrow([(155, 108), (191, 108)])
    arrow([(307, 108), (329, 108)])
    arrow([(249, 87), (249, 67)])
    c.setFont("TNR", 8.5)
    c.drawString(138, 194, "HTTPS")
    c.drawString(163, 115, "/api")
    c.drawString(256, 74, "save / read")
    c.drawCentredString(90, 54, "Also relays outbound traffic")
    c.drawCentredString(90, 42, "for the private subnet")
    c.drawCentredString(374, 45, "No public IPs")
    c.drawCentredString(374, 33, "Security-group restrictions")
    c.save()
    with pymupdf.open(path) as pdf:
        pdf[0].get_pixmap(dpi=240).save(TMP / "architecture.png")
    return TMP / "architecture.png"


doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.5), Inches(11)
section.top_margin = section.bottom_margin = Inches(1)
section.left_margin = section.right_margin = Inches(1)
section.header_distance = section.footer_distance = Inches(.4)
for name in ["Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "Caption", "Header", "Footer"]:
    style = doc.styles[name]
    style.font.name = "Times New Roman"
    style.font.color.rgb = RGBColor(0, 0, 0)
    props = style.element.get_or_add_rPr()
    fonts = props.find(qn("w:rFonts"))
    if fonts is not None:
        for attr in ["asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"]:
            fonts.attrib.pop(qn("w:" + attr), None)
        for attr in ["ascii", "hAnsi", "eastAsia", "cs"]:
            fonts.set(qn("w:" + attr), "Times New Roman")
normal = doc.styles["Normal"]
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.1
normal.paragraph_format.space_after = Pt(6)
doc.styles["Title"].font.size = Pt(18)
doc.styles["Subtitle"].font.size = Pt(14)
doc.styles["Heading 1"].font.size = Pt(15)
doc.styles["Heading 1"].paragraph_format.space_before = Pt(12)
doc.styles["Heading 1"].paragraph_format.space_after = Pt(6)
doc.styles["Heading 2"].font.size = Pt(12)
doc.styles["Heading 2"].font.bold = True
for name in ["Heading 1", "Heading 2", "Caption"]:
    doc.styles[name].paragraph_format.keep_with_next = True
doc.styles["Caption"].font.size = Pt(10.5)
for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
    border.set(qn("w:val"), "nil")
header = section.header.paragraphs[0]
header.text = "DA510 Cloud Computing - BeforeSubmit"
header.runs[0].font.size = Pt(10)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run("Page ").font.size = Pt(10)
for instruction, following in [("PAGE", " of "), ("NUMPAGES", "")]:
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), instruction)
    footer._p.append(field)
    footer.add_run(following).font.size = Pt(10)


def para(text, size=None):
    p = doc.add_paragraph(text)
    p.paragraph_format.widow_control = True
    if size:
        for run in p.runs:
            run.font.size = Pt(size)
    return p


def heading(text, level=1):
    return doc.add_heading(text, level=level)


def link(text, url, paragraph=None):
    p = paragraph or doc.add_paragraph()
    relationship = p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Times New Roman")
    fonts.set(qn("w:hAnsi"), "Times New Roman")
    props.append(fonts)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "16537E")
    props.append(color)
    run.append(props)
    node = OxmlElement("w:t")
    node.text = text
    run.append(node)
    hyperlink.append(run)
    p._p.append(hyperlink)
    return p


def table(headers, rows, widths, size=11, numeric=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for col, width in zip(t.columns, widths):
        col.width = Inches(width)
    for i, text in enumerate(headers):
        t.rows[0].cells[i].text = text
    for values in rows:
        cells = t.add_row().cells
        for i, value in enumerate(values):
            cells[i].text = str(value)
    borders = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        element = OxmlElement("w:" + edge)
        for key, value in [("val", "single"), ("sz", "4"), ("color", "D9D9D9")]:
            element.set(qn("w:" + key), value)
        borders.append(element)
    t._tbl.tblPr.append(borders)
    repeat = OxmlElement("w:tblHeader")
    t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row_index, row in enumerate(t.rows):
        no_split = OxmlElement("w:cantSplit")
        row._tr.get_or_add_trPr().append(no_split)
        for i, cell in enumerate(row.cells):
            cell.width = Inches(widths[i])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            margins = OxmlElement("w:tcMar")
            for edge in ["top", "left", "bottom", "right"]:
                item = OxmlElement("w:" + edge)
                item.set(qn("w:w"), "75")
                item.set(qn("w:type"), "dxa")
                margins.append(item)
            cell._tc.get_or_add_tcPr().append(margins)
            if row_index == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "E9ECEF")
                cell._tc.get_or_add_tcPr().append(shade)
            for p in cell.paragraphs:
                if i in numeric:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.0
                if row_index == 0:
                    p.paragraph_format.keep_with_next = True
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(size)
                    run.bold = row_index == 0
    return t


def code(lines):
    for line in lines:
        p = para(line, 10.5)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(6)


def new_page():
    doc.add_page_break()


# Page 1: purpose and the actual student-facing workflow.
doc.add_paragraph("BeforeSubmit", style="Title")
doc.add_paragraph("Cloud Application Final Report", style="Subtitle")
para("Daniel Dake\nDA510 - CSC/DA/AI 410/510, Fall 2026\nInstructor: Dr. Kelley\nDecember 15, 2026", 11)
link("Live application: " + URL, URL)
link("Repository: " + REPO, REPO)
heading("1. Purpose and user workflow")
para("BeforeSubmit helps college students catch submission requirements they may have overlooked. Assignment instructions often mix deliverables, formatting rules, deadlines and demonstration requirements across several paragraphs. A student can finish the substantive work yet miss one of these details.")
para("The prototype converts pasted instructions into an editable checklist. Each suggested action includes a passage copied from the instructions. The student checks the suggestion against its source, edits it if needed, saves the checklist and returns to mark progress. The app organizes requirements; it does not grade completed work or certify compliance.")
heading("A small example", 2)
para('Input: "Submit a PDF report. Include an architecture diagram. Record a five-minute demonstration video."')
table(["Generated action", "Supporting passage"], [
    ["Submit a PDF report.", "Submit a PDF report."],
    ["Include an architecture diagram.", "Include an architecture diagram."],
    ["Record a five-minute demonstration video.", "Record a five-minute demonstration video."],
], [3.25, 3.25])
para("The deployed model recovered all three actions in this sample. The student can revise an action, inspect its quotation, check it off and reopen the saved work. The first version requests instructions only, not grades, completed assignments, school credentials or email addresses. Students should remove personal details before pasting text.")

# Page 2: deployed architecture and why the cloud components matter.
new_page()
heading("2. Deployed AWS architecture")
para("All application components run on AWS in Ohio (us-east-2). A public HTTPS entry point serves the interface; the application/database and model instances have no public IP addresses. The layout adapts the public-proxy/private-service pattern used in my earlier Gitea assignment [6], with a separate model role for this project.")
p = doc.add_paragraph()
p.add_run().add_picture(str(diagram()), width=Inches(6.5))
for inline in p._p.xpath('.//wp:docPr'):
    inline.set("descr", "Browser connects by HTTPS to public Nginx. Nginx forwards API requests to private FastAPI, which accesses loopback MongoDB and private CPU vLLM. The public host also relays private outbound traffic.")
caption = doc.add_paragraph("Figure 1. Actual deployment and request boundaries, derived from the deployment configuration and AWS verification [2].", style="Caption")
caption.paragraph_format.keep_with_next = True
table(["Host and service", "Purpose and boundary"], [
    ["Public t3.small\n2 vCPUs, 2 GiB RAM", "Compiled React and Nginx; public HTTPS 443 and HTTP 80 redirect/certificate validation. Operator SSH is restricted to one /32 address."],
    ["Private t3.small\n2 vCPUs, 2 GiB RAM", "FastAPI accepts TCP 8000 only from the proxy group. MongoDB binds to 127.0.0.1:27017 on the same host."],
    ["Private m7i-flex.large\n2 vCPUs, 8 GiB RAM", "CPU vLLM accepts TCP 8001 only from the application group. Browser users cannot call the model directly."],
], [2.1, 4.4], 10.5)
para("A signed-in request flows from React through Nginx to FastAPI, which checks the session and sends a schema-constrained request to vLLM. FastAPI validates the response and quotations, checks the session again, and saves the result with its owner in MongoDB. The browser receives an editable draft.")
para("Cloud hosting makes the workflow accessible from another device without requiring the student to install MongoDB or run a model. Persistent MongoDB retains account/session state and saved progress; the private model host supplies shared inference behind application access controls.")

# Page 3: implemented access rules and first-admin command.
new_page()
heading("3. Accounts, storage and access controls")
para("Users sign in with a username and password. There is no self-registration or email step. The administrator creates and deletes regular accounts; FastAPI enforces this role on the server, so hiding a button is not the security boundary. Passwords use Argon2id hashes.")
table(["Stored record", "Relevant fields and protections"], [
    ["User", "Username, password hash, role and creation time; one initial administrator."],
    ["Session", "SHA-256 hash of an opaque random token, owner, expiry and CSRF token; account existence is rechecked on requests."],
    ["Checklist", "Owner, title, source instructions, items, supporting passages, completion state, revision and timestamps; generated drafts include model/latency metadata."],
], [1.35, 5.15])
para("The browser receives a Secure, HttpOnly, SameSite=strict cookie scoped to /api. Mutating requests require the expected origin/custom request header and an in-memory CSRF token. Saved-result reads and updates match both checklist ID and owner ID; even an administrator cannot inspect another user's checklist.")
para("Logout removes the session. Account deletion removes the user, sessions and owned checklists. Each authenticated request rechecks the user record, preventing an old session from restoring a deleted account's access. Revision checks reject conflicting edits rather than silently overwriting newer work.")
heading("Initial administrator setup", 2)
para("On the private application host, the exact setup command is:")
code(["cd /opt/beforesubmit/backend", "sudo -u beforesubmit /opt/beforesubmit/venv/bin/python \\", "    -m app.cli create-admin"])
para("On a fresh database, the command prompts for a username, password and confirmation, creates a hashed administrator account and exits. If an administrator exists, it reports that fact without asking for another password or creating another admin.")
para("The cloud CLI was exercised in an isolated disposable database: first-run creation, hash verification and repeat-run idempotency passed, then that database was removed. The production administrator was migrated from development with its ID, username, hash and role preserved. Its credentials were not reset or included in the report [2].")

# Page 4: operations and cost-controlled cleanup.
new_page()
heading("4. Deployment and operations")
para("Source, dependencies and deployment configuration are maintained in one GitHub repository. React/TypeScript is compiled for Nginx; Vite is used only for development. FastAPI runs as a restricted systemd service in a Python virtual environment. MongoDB and CPU vLLM run in restart-enabled Docker containers on their assigned private hosts.")
para("The AWS CLI uses a dedicated IAM profile and a customer-managed policy restricted to the named assignment stack, project-tagged resources and Ohio. No organization policy was changed. Deployment records the immutable CloudFormation stack ARN, account, region, native public-key ID and resource inventory in ignored local state. Only the public SSH key is imported into AWS.")
heading("Repeatable commands", 2)
para("From the repository root with the beforesubmit environment active:")
code(["python deployment/deploy.py prepare", "python deployment/deploy.py launch", "python deployment/deploy.py install", "python deployment/verify_aws.py", "python deployment/verify_admin_setup.py", "python deployment/measure_aws_model.py"])
para("The deployment guide lists required IAM setup and placeholder settings. Private .env files hold configuration; credentials and deployment SSH state stay out of Git. The AWS API uses local MongoDB, the private model address and the public HTTPS origin. COOKIE_SECURE is true. The model image and revision are pinned; requests disable thinking and request logging.")
heading("Persistence and cost", 2)
para("Encrypted gp3 root volumes total 68 GiB. MongoDB data and model caches persist on their host volumes. The public proxy also provides private outbound access, avoiding a managed NAT Gateway's additional hourly and data-processing charges [5]. This is a single-AZ class prototype, not a highly available production deployment.")
para("AWS reported the selected instance types as free-tier eligible. That label does not establish a zero bill: account credits/offers, instance use, disks, public IPv4, transfer and possible CPU credits still affect charges. No automatic deletion date is scheduled because the professor must have time to review the project.")
heading("Shutdown after marking", 2)
code(["python deployment/deploy.py delete --confirm-delete"])
para("Run this only after authorizing removal. The script checks the account and project tag, deletes the recorded stack and imported key ID, waits for completion, and checks tagged instances, disks, addresses, snapshots and VPCs. Root volumes delete on termination, so this also removes assignment data. Development databases and unrelated resources are outside this cleanup scope. The accepted deployment has not been torn down.")

# Page 5: observed checks, without treating inferred behavior as measurements.
new_page()
heading("5. Verification against the assignment")
para("On December 15, the deployed HTTPS workflow passed 33 checks. The actual administrator setup CLI passed four further checks in a fresh disposable cloud database. The test accounts and temporary administrator verification session were removed afterward. The following summarizes observed results, not proposed tests [1, 2].")
table(["Required behavior", "Observed cloud result"], [
    ["Initial-admin command", "Fresh database creates one administrator with a verified Argon2id hash; second invocation exits without another admin. Production administrator unchanged."],
    ["Regular-user sign-in", "Both disposable accounts sign in over HTTPS. Secure, HttpOnly and SameSite=strict cookie attributes confirmed."],
    ["Server-side roles", "Regular-user account-creation POST returns 403; administrator listing confirms no new account was created."],
    ["Authenticated model access", "Signed-in user generates a stored result through actual private vLLM. A new generation request after logout returns 401."],
    ["Review and ownership", "Owner edits/checks off an item. Second user cannot read, change or delete it; administrator cannot read it either."],
    ["Restart persistence", "Saved text, completion and session survive API and MongoDB restart. User logs out, signs back in and retrieves saved progress."],
    ["Account deletion", "Deleting the active user revokes its session. Saved-result access returns 401 and a fresh login with deleted credentials returns 401."],
    ["Private backends", "AWS metadata confirms no public IP on application/database or model host. Proxy public ports 27017, 8000 and 8001 are inaccessible."],
], [1.65, 4.85], 10.5)
heading("Method and evidence", 2)
para("The workflow verifier uses separate HTTP clients for two regular users and an authorized, ten-minute administrator session seeded over SSH. This exercises cloud account management without recording the owner's administrator password. Regular-user password authentication is tested directly. Personal administrator password entry and browser presentation are not claimed as automated checks.")
para("Machine-readable evidence is in docs/AWS_SUBMISSION_VERIFICATION.json and docs/AWS_ADMIN_SETUP_VERIFICATION.json. The earlier 25-check run remains in AWS_WORKFLOW_MEASUREMENT.json; the warm model sample is in AWS_MODEL_MEASUREMENT.json. The baseline local suite also recorded 31 backend tests, 15 frontend tests and a production build passing. Local GPU results are not substituted for cloud evidence.")

# Page 6: measured model behavior and capacity reasoning.
new_page()
heading("6. Model measurements and design decisions")
para("The deployed open-weight model is Qwen/Qwen3-0.6B, served by CPU vLLM 0.21.0 [3, 4]. The model revision is c1899de289a04d12100db370d81485cdf75e47ca. The configuration uses BF16, one sequence, an 8,192-token context and a 1 GiB KV cache. Automatic extraction accepts up to 12,000 characters; the cloud output budget is 1,536 tokens.")
table(["Cloud measurement", "Latency (s)", "Prompt / output tokens", "Supported items"], [
    ["First HTTPS workflow", f"{initial['model']['elapsed_ms']/1000:.3f}", f"{initial['model']['prompt_tokens']} / {initial['model']['completion_tokens']}", "3"],
    ["Warm model-client repeat", f"{warm['generation']['elapsed_ms']/1000:.3f}", f"{warm['generation']['prompt_tokens']} / {warm['generation']['completion_tokens']}", "3"],
    ["Final 33-check workflow", f"{final['model']['elapsed_ms']/1000:.3f}", f"{final['model']['prompt_tokens']} / {final['model']['completion_tokens']}", str(final['model']['accepted_items'])],
], [2.25, .85, 1.6, 1.8], 10.5, numeric=(1, 2, 3))
para("Latency is measured in the Python model client from immediately before its non-streaming HTTP POST until the complete vLLM response arrives. Downloads, startup, browser rendering, quotation validation and database saving are outside that interval. The first full HTTPS generation request took 27.265 seconds. Prefix caching was enabled; randomized source markers cause small prompt-token differences.")
para("All three runs used the short PDF-report/diagram/video example on page 1. They returned all three explicit requirements with supported quotations and no exclusions. These are individual observations, not an average, percentile, broad accuracy study or load benchmark.")
heading("Evidence-based model choice", 2)
para("The initial 1.5B CPU trial caused heavy swap pressure during startup on the 8 GiB host. The smaller 0.6B model initialized and completed the required cloud workflow. That tradeoff favors a feasible, slower CPU prototype over assuming that the locally tested 4B GPU configuration can run on the allowed cloud hardware. The GPU and cloud measurements have different models/hardware and are not a speed comparison.")
heading("If twenty times as many requests arrived", 2)
para("Model inference and the admission gate would limit throughput first. The API permits one active generation per process; concurrent generation requests receive 429 rather than joining an unbounded queue. With one API process, a simultaneous burst of 20 generation requests would admit at most one while the gate is occupied. This follows from the code and is not a measured 20-user load test.")
para("A short request taking roughly 19 seconds suggests only about three sequential requests per minute before other overhead, under similar conditions. A production expansion would need measured load tests, a bounded job queue, user-visible retry/progress handling and additional appropriately sized model capacity. Ordinary saved-checklist operations do not require model inference.")

# Page 7: limits, AI use, provenance and references.
new_page()
heading("7. Limitations and AI-use disclosure")
para("Exact quotation matching is a useful guardrail, not proof of a complete or correct checklist. The model may omit a requirement, misinterpret a passage or exceed its output budget on long instructions. The app retains only source-supported suggestions and requires review/editing; if extraction fails, it preserves the input and offers manual creation. Completion remains the student's assertion.")
para("The prototype is intentionally small: one availability zone, one application/database host and one model host. It has no demonstrated high-availability or backup recovery arrangement, broad usability study or sustained load-test result. HTTPS terminates at Nginx; private API/model calls use HTTP within the restricted VPC. Students should not paste confidential material. Usernames, password hashes, instructions and saved progress are still stored, so limited collection is not the same as collecting no user data.")
para("The public hostname depends on external sslip.io DNS and the proxy's current public IPv4 address. Stopping/starting that instance can change the address and require reconfiguring HTTPS and sharing an updated URL. Resources remain running for review and will be removed only after marking is complete and deletion is requested.")
heading("AI assistance and development history", 2)
para("I used OpenAI Codex extensively for discussing the product, implementation, environment setup, model integration, AWS CLI/configuration, testing, troubleshooting, documentation and drafting this report. I supplied the assignment, chose the project direction, configured account access and tested the account workflow. AI use is disclosed in the repository README. I remain responsible for checking the implementation and interpreting its results.")
para("The repository preserves meaningful increments, including owner-restricted storage (4645c92), editable checklist UI (f274481), authenticated AI generation (e799653), local verification (c2cb6a0), deployment preparation (7a333d2) and accepted AWS deployment/evidence (cee82dd). The final report and expanded verification are added as a further increment; this is not a single final source upload.")
heading("References", 2)
para("[1] Take-Home Final Project. CSC/DA/AI 410/510, Fall 2026, pp. 1-4. Course handout supplied with this project.", 10.5)
link("[2] Dake, D. BeforeSubmit repository: source, deployment configuration and recorded verification.", REPO)
link("[3] vLLM Project. CPU installation and serving, version 0.21.0.", "https://docs.vllm.ai/en/v0.21.0/getting_started/installation/cpu/")
link("[4] Qwen Team. Qwen3-0.6B model card and open-weight model files.", "https://huggingface.co/Qwen/Qwen3-0.6B")
link("[5] Amazon Web Services. Pricing for NAT gateways.", "https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-pricing.html")
para("[6] Dake, D. DA510 Assignment 3 Submission Report, revised. November 2026. Unpublished coursework supplied as an architecture reference.", 10.5)

doc.core_properties.title = "BeforeSubmit - Cloud Application Final Report"
doc.core_properties.subject = "DA510 final project submission"
doc.core_properties.author = "Daniel Dake"
doc.core_properties.keywords = "BeforeSubmit, DA510, AWS, FastAPI, MongoDB, vLLM"
doc.core_properties.comments = "Report generated from recorded project evidence; AI assistance disclosed in the report."
destination = OUT / "DA510_BeforeSubmit_Final_Report.docx"
doc.save(destination)
print(destination)
