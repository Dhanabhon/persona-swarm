const globalInstall = "npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex";
const quickReview = lang => "$persona-swarm quick --evidence .persona-swarm/evidence/A.md --language " + lang;

function installation(lang) {
  const t = (th, en) => lang === "th" ? th : en;
  return [
    ["lead", t(
      "ติดตั้งครั้งเดียวต่อบัญชีผู้ใช้บนเครื่องนี้ แล้วเปิดโปรเจกต์ใดก็ได้ใน Codex โดยไม่ต้องใช้คำสั่ง git clone",
      "Install once for your user account on this computer. Open any project in Codex without cloning the repository."
    )],
    ["note", t("ทำไมต้องใช้ Python?", "Why Python?"), t(
      "AI จำลองมุมมองผู้ใช้ ส่วน Python ตรวจรูปแบบคำตอบ คำนวณคะแนน และสร้างรายงานในเครื่อง คุณไม่ต้องเขียนโปรแกรมเอง คำสั่ง npx ด้านล่างติดตั้งเฉพาะสกิล ก่อนประเมินต้องมี Python และไลบรารีที่รองรับ",
      "AI simulates user perspectives. Python checks response formats, calculates scores and builds reports locally. You do not need to write code. The npx command installs the skill only. A working Python environment with the required packages is still needed for evaluation."
    )],
    ["link", t("เปรียบเทียบวิธีติดตั้งและดูสถานะ Manager รุ่น v0.8.0", "Compare installation options and check Manager v0.8.0 status"), "#manager"],
    ["h2", t("ติดตั้งครั้งเดียวด้วย npx", "Install once with npx")],
    ["p", t(
      "ใช้ Node.js ที่มี `npx` เปิด Terminal ที่โฟลเดอร์ใดก็ได้ แล้วรันคำสั่งนี้ จากนั้นให้ Codex ตรวจ Python ในโปรเจกต์ของคุณ",
      "With Node.js and `npx` available, run this command from any folder. Then ask Codex to check Python in your project."
    )],
    ["code", "Terminal", globalInstall],
    ["p", t(
      "`-g` ติดตั้งให้บัญชีผู้ใช้ปัจจุบัน ส่วน `-a codex` เลือก Codex จดพาธที่ตัวติดตั้งแสดง ปกติคือ `~/.agents/skills/persona-swarm` หากได้พาธอื่น ให้ใช้พาธนั้นในคำสั่ง Python",
      "`-g` installs for your user account. `-a codex` selects Codex. Keep the path printed by the installer, usually `~/.agents/skills/persona-swarm`. If yours differs, use the printed path in the Python commands."
    )],
    ["h2", t("เมื่อเปลี่ยนโปรเจกต์", "When you switch projects")],
    ["p", t(
      "หากติดตั้งแบบ Global แล้ว ให้ข้ามคำสั่งด้านบน เปิดโฟลเดอร์ผลิตภัณฑ์ใน Codex ใช้ Python ชุดเดิมต่อได้หากมีไลบรารีครบ แต่ละโปรเจกต์เก็บการตั้งค่า หลักฐาน และผลประเมินแยกกันใน `.persona-swarm/`",
      "Skip installation if you already installed globally. Open the product folder in Codex. You can reuse a compatible Python environment. Each project keeps settings, evidence and runs in its own `.persona-swarm/` folder."
    )],
    ["link", t("เตรียมโปรเจกต์จริงและเริ่มประเมิน", "Set up and evaluate your own project"), "#project"],
    ["link", t("มีผลรอบแรกแล้ว ไปที่การทดสอบซ้ำ", "Already have a baseline? Retest a change"), "#retest"],
    ["h2", t("ทางเลือกสำหรับทีมที่ติดตั้งเฉพาะโปรเจกต์", "Optional project-only installation")],
    ["p", t(
      "หากทีมต้องการเก็บสกิลเฉพาะในโปรเจกต์ ให้ใช้วิธีนี้แทนการติดตั้งแบบ Global เปิด Terminal ในโฟลเดอร์หลักของโปรเจกต์แล้วรัน",
      "If your team keeps the skill inside one project, choose this alternative to global installation. Run the command from that project’s root."
    )],
    ["code", "Terminal", "npx skills add Dhanabhon/persona-swarm --skill persona-swarm --project -a codex"],
    ["p", t(
      "ใช้ `.agents/skills/persona-swarm` ในโฟลเดอร์โปรเจกต์แทนพาธที่ขึ้นต้นด้วย `$HOME` หากมีทั้งสองสำเนา ตรวจว่า Codex โหลดสำเนาที่ต้องการ",
      "Use the project’s `.agents/skills/persona-swarm` path in place of the one starting with `$HOME`. If both copies exist, check which one Codex loads."
    )],
    ["link", t("ติดตั้งแล้วหาไม่พบ", "Troubleshoot skill discovery"), "#help"],
    ["link", t("ติดตั้งเองด้วยไฟล์ ZIP หรือ install.py และวิธีอัปเดต", "Manual setup with a ZIP or install.py and update instructions"), "https://github.com/Dhanabhon/persona-swarm/blob/main/docs/installation.md"]
  ];
}

function projectGuide(lang) {
  const t = (th, en) => lang === "th" ? th : en;
  const scripts = "$HOME/.agents/skills/persona-swarm/scripts";
  return [
    ["lead", t(
      "เปิดแชตใหม่ใน Codex ที่โฟลเดอร์หลักของผลิตภัณฑ์ ใช้สกิลที่ติดตั้งไว้แล้วได้เลย ไม่ต้องดาวน์โหลดซอร์สโค้ดหรือทำเดโมก่อน",
      "Open a new Codex chat in the root folder of the product you want to review. Reuse your installed skill. You can skip the source checkout and the demo."
    )],
    ["link", t("ยังไม่มีสกิล ติดตั้งแบบ Global ครั้งเดียว", "First time here? Install the skill globally"), "#install"],
    ["link", t("เตรียมโปรเจกต์แล้ว ไปที่การประเมิน", "Already set up? Go to the evaluation"), "#project/3"],
    ["h2", t("ให้ Codex ตรวจความพร้อมก่อน", "Ask Codex to check readiness")],
    ["code", "Codex", "$persona-swarm doctor"],
    ["p", t(
      "คำสั่งนี้ตรวจสภาพแวดล้อมและความพร้อมของผู้ประเมินโดยยังไม่เริ่มงาน หากเห็น `ok: true` และ `needs_init` ให้ข้ามไปตั้งโจทย์ได้เลย ไม่ต้องสร้าง Python ใหม่ทุกโปรเจกต์",
      "This checks the environment and reviewer availability without starting an evaluation. If you see `ok: true` and `needs_init`, continue to the brief. You can reuse a compatible Python environment across projects."
    )],
    ["link", t("พร้อมแล้ว ไปตั้งโจทย์", "Ready? Define your task"), "#project/2"],
    ["link", t("ทำไมต้องใช้ Python และ Manager ช่วยอะไรได้บ้าง", "Why Python and what Manager is for"), "#manager/1"],
    ["p", t(
      "หากตรวจไม่ผ่าน ให้ส่งข้อความนี้ในแชตเดิม ตรวจสิ่งที่จะดาวน์โหลดและตำแหน่งที่จะเขียนไฟล์ก่อนอนุญาต",
      "If the check fails, send this prompt in the same chat. Review the proposed downloads and file locations before authorizing changes."
    )],
    ["code", "Codex", t(
      "ช่วยตรวจว่า Persona Swarm ขาดอะไร ใช้ Python ที่ฉันไว้ใจอยู่แล้วได้ไหม ถ้าต้องติดตั้งเพิ่ม ช่วยบอกว่าจะดาวน์โหลดอะไรและเก็บไว้ที่ไหน ขออนุญาตฉันก่อนเปลี่ยนแปลงไฟล์ อย่าแก้ Python ของระบบหรือ PATH",
      "What does Persona Swarm still need? Can I reuse my trusted Python environment? Explain any downloads and file locations, then ask before making changes. Leave system Python and PATH untouched."
    )],
    ["p", t(
      "ถ้าจำเป็นต้องสร้างสภาพแวดล้อมแยก วิธีเดิมใช้ Python 3.11 ขึ้นไปพร้อม `pip` และ `venv` สคริปต์จะดาวน์โหลดไลบรารีลงใน `.persona-swarm/.venv` ของโปรเจกต์ จากนั้นให้ตรวจด้วย doctor อีกครั้ง",
      "For a separate environment, the existing setup uses Python 3.11 or newer with `pip` and `venv`. The script downloads packages into the project’s `.persona-swarm/.venv`. Repeat the doctor check afterward."
    )],
    ["setup", t("ตัวเลือกขั้นสูง · ตั้งค่าด้วย Terminal", "Advanced · Set up manually in a terminal"), [
      ["macOS / Linux", `PS_SCRIPTS="${scripts}"\npython3.11 -BEs -X utf8 "$PS_SCRIPTS/setup_runtime.py" --project .\n.persona-swarm/.venv/bin/python -BEs -X utf8 "$PS_SCRIPTS/doctor.py" --project .`],
      ["Windows PowerShell", `$PsScripts = "${scripts}"\npy -3.11 -BEs -X utf8 "$PsScripts/setup_runtime.py" --project .\n.\\.persona-swarm\\.venv\\Scripts\\python.exe -BEs -X utf8 "$PsScripts/doctor.py" --project .`]
    ], t(
      "เลือกชุดคำสั่งตามระบบ รันในโฟลเดอร์หลักของโปรเจกต์ (`--project .`) ระบุพาธสกิลและเวอร์ชัน Python ที่ติดตั้ง หากมี `.persona-swarm/.venv` ที่พร้อมใช้แล้ว ให้ข้ามบรรทัด `setup_runtime.py` คง `-BEs -X utf8` ไว้เพื่อป้องกันการเขียนแคชในโฟลเดอร์สกิล",
      "Choose your system and run these commands from the product folder (`--project .`). Adjust your Python version and skill path. With a working `.persona-swarm/.venv`, skip the `setup_runtime.py` line. Keep `-BEs -X utf8` to avoid writing caches into the skill folder."
    )],
    ["h2", t("ตั้งโจทย์ใน Codex", "Define the task in Codex")],
    ["p", t(
      "เริ่มโปรเจกต์ใหม่ด้วยคำสั่งนี้ในแชตเดิม หากตั้งค่าไว้แล้วให้ตรวจโจทย์และหลักฐานก่อนเริ่มประเมิน",
      "For a new project, send this prompt in the same chat. If already initialized, review your brief and evidence before starting."
    )],
    ["code", "Codex", "$persona-swarm init"],
    ["list", [
      t("เขียนโจทย์ จุดเริ่ม จุดหยุด และเกณฑ์ที่ตรวจได้ใน `.persona-swarm/product.md`", "Write the task, starting point, stopping rule and observable success criteria in `.persona-swarm/product.md`."),
      t("ตรวจเวอร์ชัน กลุ่มผู้ใช้ และบทบาทใน `.persona-swarm/config.yaml` ปรับให้ตรงกับผลิตภัณฑ์", "Review the version, audience and roles in `.persona-swarm/config.yaml` and tailor them to your product."),
      t("สร้างโฟลเดอร์ `.persona-swarm/evidence/` หากยังไม่มี บันทึกข้อความหน้าจอที่ลบข้อมูลส่วนตัวและรหัสลับแล้วใน `A.md` ตรวจว่า Git ละเว้นข้อมูลเหล่านี้", "Create `.persona-swarm/evidence/` if needed. Save the screen text there as `A.md`, with personal data and secrets removed. Confirm Git ignores the study data.")
    ]],
    ["link", t("ดูวิธีเขียนโจทย์และเลือก Persona", "Write a brief and choose personas"), "#personas"],
    ["h2", t("ดูแผนแล้วประเมินรุ่น A", "Preview and evaluate version A")],
    ["p", t(
      "ตรวจรายชื่อและประมาณการก่อนเริ่ม `--preview` แสดงแผนงานและจำนวนโทเคนที่คาดว่าจะใช้ โดยยังไม่เรียกผู้ประเมิน",
      "Check the roster and estimate first. `--preview` shows the proposed work and token estimate without starting reviewers."
    )],
    ["code", "Codex", "$persona-swarm generate"],
    ["code", "Codex", quickReview(lang) + " --preview"],
    ["p", t(
      "เมื่อพร้อมและ Codex เปิดผู้ประเมินในบริบทแยกกันได้ ให้ส่งคำสั่งนี้ ให้แต่ละรายเห็นเฉพาะโจทย์ของตนกับหลักฐานรุ่น A",
      "When Codex can start independent reviewers and you are ready, send this prompt. Give each reviewer only their brief and the evidence for version A."
    )],
    ["code", "Codex", quickReview(lang)],
    ["h2", t("เก็บรหัสรอบสำหรับทดสอบซ้ำ", "Save the baseline for retesting")],
    ["p", t(
      "จด `run_id` ของรอบที่เสร็จสมบูรณ์ เปิด `SUMMARY.md` ใน `.persona-swarm/runs/<run-id>/` เก็บไฟล์ A และผลเดิมไว้ เมื่อปรับผลิตภัณฑ์แล้วให้เก็บหลักฐานใหม่เป็น `B.md` ในโฟลเดอร์หลักฐานเดิม",
      "Save the completed run’s `run_id` and read `SUMMARY.md` under `.persona-swarm/runs/<run-id>/`. Preserve A and its results. After changing the product, save fresh evidence as `B.md` in the same evidence folder."
    )],
    ["link", t("อ่านรายงานและตรวจหลักฐาน", "Interpret the report"), "#reports"],
    ["link", t("ทดสอบรุ่น B ด้วย Persona ชุดเดิม", "Retest B with the same personas"), "#retest"],
    ["link", t("วางแผนวัดผลกับผู้ใช้จริง", "Plan a real-user study"), "#impact"]
  ];
}
const startChapters = {
  install: { th: installation("th"), en: installation("en") },
  project: { th: projectGuide("th"), en: projectGuide("en") },
  demo: {
    th: [
      ["lead", "ลองประเมิน Pocket Pages แอปบันทึกส่วนตัวสมมติ จากข้อความบนหน้าจอเวอร์ชัน A แล้วเก็บเวอร์ชัน B ไว้ทดสอบซ้ำ"],
      ["note", "เดโมนี้เป็นทางเลือก", "ใช้ Git เพื่อดาวน์โหลดไฟล์ตัวอย่างในโฟลเดอร์ทดลองแยกต่างหาก ข้ามบทนี้ได้เลยเมื่อประเมินผลิตภัณฑ์ของคุณเอง"],
      ["link", "ไปที่การประเมินโปรเจกต์จริง", "#project"],
      ["h2", "สร้างโปรเจกต์ตัวอย่าง"],
      ["p", "ใช้ Git และ Python 3.11 ขึ้นไป เปิด Terminal ในโฟลเดอร์สำหรับทดลอง หากมีซอร์สโค้ดอยู่แล้ว ให้เปิดโฟลเดอร์หลักของ repo แล้วข้ามสองบรรทัดแรก"],
      ["code", "Terminal", "git clone https://github.com/Dhanabhon/persona-swarm.git\ncd persona-swarm\npython -m venv .venv"],
      ["p", "บน macOS และ Linux ใช้ `python3.11` แทน `python` ได้ ส่วน Windows ใช้ `py -3.11` จากนั้นเปิดใช้งานสภาพแวดล้อมด้วยคำสั่งที่ตรงกับระบบของคุณ"],
      ["p", "macOS และ Linux"],
      ["code", "Terminal", "source .venv/bin/activate"],
      ["p", "Windows PowerShell"],
      ["code", "Terminal", ".\\.venv\\Scripts\\Activate.ps1"],
      ["p", "ทำต่อใน Terminal เดิม เลือกชื่อโฟลเดอร์ใหม่ที่ยังไม่มีอยู่ ตัวติดตั้งจะคัดลอกสกิล ข้อมูลตั้งต้น และไฟล์หน้าจอทั้งสองเวอร์ชันลงในโฟลเดอร์ว่างนี้"],
      ["code", "Terminal", "python -m pip install .\nmkdir ../pocket-pages-demo\npython install.py --project ../pocket-pages-demo --example mobile-app\npython -c \"import sys; print(sys.executable)\""],
      ["h2", "ตรวจผู้ประเมินก่อนเริ่ม"],
      ["p", "เปิดโฟลเดอร์ `pocket-pages-demo` ใน Codex หากหาไลบรารีไม่พบ ให้บอก Codex ให้ใช้พาธ Python ที่พิมพ์ออกมาบรรทัดสุดท้าย ส่งคำสั่งต่อไปนี้ทีละข้อความในแชต"],
      ["code", "Codex", "$persona-swarm doctor"],
      ["code", "Codex", "$persona-swarm generate"],
      ["p", "ตรวจว่ามี Buyer, Customer และ Brand อย่างละหนึ่งราย ทั้งสองคำสั่งยังไม่เริ่มประเมิน"],
      ["h2", "ดูประมาณการแล้วรันเวอร์ชัน A"],
      ["p", "ดูจำนวนงานและโทเคนโดยไม่เปิดผู้ประเมิน ตัวอย่างนี้ใช้ `full` ตามรายชื่อสามบทบาทในไฟล์ตั้งค่า"],
      ["code", "Codex", "$persona-swarm full --evidence A.md --language th --preview"],
      ["p", "เมื่อพร้อม ให้ส่งคำสั่งด้านล่างในเซสชันที่เปิดผู้ประเมินแยกกันได้ ให้แต่ละรายเห็นเฉพาะโจทย์ของตนกับหลักฐานเวอร์ชัน A"],
      ["code", "Codex", "$persona-swarm full --evidence A.md --language th"],
      ["h2", "เก็บรหัสรอบอ้างอิง"],
      ["p", "เมื่อรอบเสร็จ ให้จด `run_id` แล้วเปิด `SUMMARY.md` ใน `.persona-swarm/runs/<run-id>/` ตรวจจำนวนงานที่เสร็จและส่วนที่ยังยืนยันไม่ได้ เก็บทั้งโฟลเดอร์ไว้เทียบกับ `B.md`"],
      ["note", "ขอบเขตของตัวอย่าง", "ผู้ประเมินอ่านข้อความบนหน้าจอเท่านั้น ผลนี้บอกได้ว่าคำอธิบายชัดแค่ไหน แต่ยังยืนยันการกู้คืนบันทึกหรือการชำระเงินจริงไม่ได้"],
      ["link", "อ่านรายงานและตรวจหลักฐาน", "#reports"],
      ["link", "ทดสอบซ้ำด้วยเวอร์ชัน B", "#retest/5"]
    ],
    en: [
      ["lead", "Review Pocket Pages, a fictional private journal, using the screen text from version A. Save version B for a matched retest."],
      ["note", "Optional demo", "This walkthrough uses Git to get sample files in a separate practice folder. Skip this chapter when evaluating your own product."],
      ["link", "Go to your own project", "#project"],
      ["h2", "Create the sample project"],
      ["p", "Use Git and Python 3.11 or later. Open a terminal in a folder for experiments. If you already have the source, open the repository root and skip the first two lines."],
      ["code", "Terminal", "git clone https://github.com/Dhanabhon/persona-swarm.git\ncd persona-swarm\npython -m venv .venv"],
      ["p", "You can substitute `python3.11` for `python` on macOS and Linux or `py -3.11` on Windows. Activate the environment with the command for your system."],
      ["p", "macOS and Linux"],
      ["code", "Terminal", "source .venv/bin/activate"],
      ["p", "Windows PowerShell"],
      ["code", "Terminal", ".\\.venv\\Scripts\\Activate.ps1"],
      ["p", "Continue in the same terminal. Choose a new folder name. The installer copies the skill, project settings and both screen transcripts into that empty folder."],
      ["code", "Terminal", "python -m pip install .\nmkdir ../pocket-pages-demo\npython install.py --project ../pocket-pages-demo --example mobile-app\npython -c \"import sys; print(sys.executable)\""],
      ["h2", "Check the reviewers"],
      ["p", "Open `pocket-pages-demo` in Codex. If it cannot find the dependencies, ask it to use the Python path printed on the last line. Send the following prompts one at a time in chat."],
      ["code", "Codex", "$persona-swarm doctor"],
      ["code", "Codex", "$persona-swarm generate"],
      ["p", "Check for one Buyer, one Customer and one Brand reviewer. Neither prompt starts an evaluation."],
      ["h2", "Preview the plan and evaluate A"],
      ["p", "Check the assignment count and token estimate before starting any workers. Here, `full` uses the three roles listed in the sample configuration."],
      ["code", "Codex", "$persona-swarm full --evidence A.md --language en --preview"],
      ["p", "When ready, send the next prompt in a session that supports independent workers. Give each reviewer only their own brief and version A evidence."],
      ["code", "Codex", "$persona-swarm full --evidence A.md --language en"],
      ["h2", "Save the baseline ID"],
      ["p", "Once the run finishes, note the `run_id` and open `SUMMARY.md` under `.persona-swarm/runs/<run-id>/`. Check how many assignments finished and what remains unverified. Keep the entire folder for comparison with `B.md`."],
      ["note", "What the sample shows", "Reviewers read a screen transcript. Their responses tell you how they understood the wording. Actual journal recovery and payment remain unverified."],
      ["link", "Read the report and check evidence", "#reports"],
      ["link", "Retest with version B", "#retest/5"]
    ]
  },

  "personas": {
    th: [
      ["lead", "เลือกการตัดสินใจหนึ่งเรื่องที่อยากสังเกต แล้วกำหนดว่าผู้ประเมินแต่ละคนรู้อะไร เห็นอะไร และควรหยุดตรงไหน"],
      ["h2", "เริ่มจากประเภทผลิตภัณฑ์"],
      ["p", "เปิดโฟลเดอร์ผลิตภัณฑ์ใน Codex เลือกค่าตั้งต้นให้ใกล้กับผลิตภัณฑ์ของคุณ เช่น `mobile-app` สำหรับแอปมือถือ คำสั่งนี้สร้างเฉพาะไฟล์ที่ยังขาด"],
      ["code", "Codex", "$persona-swarm init --preset mobile-app"],
      ["table", ["ไฟล์ใน `.persona-swarm/`", "สิ่งที่ต้องเตรียม"], [
        ["`product.md`", "โจทย์ จุดเริ่ม และจุดหยุดที่ทุกบทบาทอ่านได้"],
        ["`brand.md`", "คำสัญญาที่อนุมัติแล้ว เฉพาะ Brand เท่านั้น หากไม่มีให้เว้นว่าง"],
        ["`config.yaml`", "เวอร์ชัน กลุ่มเป้าหมาย รายชื่อผู้ประเมิน และสถานการณ์"]
      ]],
      ["h2", "เขียนโจทย์โดยไม่เฉลย"],
      ["p", "ยกตัวอย่าง Pocket Pages ให้ผู้ประเมินเลือกเองว่าจะใช้แผนใดหรือจะยังไม่เริ่ม หลีกเลี่ยงการบอกว่าต้องเลือก Plus หรือชี้จุดที่คาดว่าจะพบปัญหา"],
      ["code", "product.md", "คุณมีโทรศัพท์หนึ่งเครื่องและอยากเริ่มบันทึกส่วนตัว\nเริ่มที่หน้า Welcome แล้วเลือกว่าจะเริ่มอย่างไร\nอธิบายค่าใช้จ่ายและวิธีเก็บสำเนาที่กู้คืนได้จากข้อมูลที่เห็น\nหยุดก่อนพิมพ์ข้อความส่วนตัว เข้าสู่ระบบ หรือชำระเงิน"],
      ["h2", "กำหนดบทบาทให้ตรงกับงาน"],
      ["p", "แก้ส่วนที่เกี่ยวข้องใน `.persona-swarm/config.yaml` ตามตัวอย่างนี้ รายการ `personas` และ `scenarios` จะแทนที่รายการเดิม ระวังอย่าเพิ่มคีย์เดิมซ้ำ"],
      ["code", "YAML", "version: 1\nproduct:\n  name: Pocket Pages\n  type: mobile-app\n  version: A\n  audience: ผู้ที่อยากจดบันทึกส่วนตัวบนโทรศัพท์หนึ่งเครื่อง\n  task: เลือกวิธีเริ่มบันทึกและเก็บสำเนาที่กู้คืนได้\n  success: ระบุขั้นตอนถัดไป ค่าใช้จ่าย และเงื่อนไขการสำรองข้อมูลได้\npersonas:\n  - {type: buyer, count: 1}\n  - {type: customer, count: 1}\n  - {type: brand, count: 1}\nscenarios: [concept-validation]\nevaluation:\n  language: th"],
      ["list", ["`buyer` พิจารณาราคาและเงื่อนไขก่อนตัดสินใจ", "`customer` ดูว่าจะเริ่มบันทึกและกลับมาใช้งานต่อได้อย่างไร", "`brand` เทียบถ้อยคำกับคำสัญญาของผลิตภัณฑ์ แยกจากเสียงของลูกค้า"]],
      ["h2", "ทบทวนรายชื่อและหลักฐาน"],
      ["code", "Codex", "$persona-swarm generate"],
      ["p", "ตรวจว่าบทบาทและข้อจำกัดต่างกันตรงไหน ถ้าสองโปรไฟล์เหมือนกันเกินไป ให้ปรับบริบทก่อนรัน วางข้อความหน้าจอที่ลบข้อมูลระบุตัวบุคคลแล้วไว้ใน `.persona-swarm/evidence/A.md` และใช้พาธนี้ในคำสั่ง"],
      ["code", "Codex", "$persona-swarm full --evidence .persona-swarm/evidence/A.md --preview"],
      ["note", "ก่อนส่งให้ผู้ประเมิน", "ตรวจว่า Git ละเว้นข้อมูลการศึกษา เอารหัสผ่าน ชื่อลูกค้า และเฉลยออกจากหลักฐาน แยกผลรอบก่อนออกจากโจทย์เสมอ"],
      ["link", "เลือกโหมดการประเมิน", "#modes"],
      ["link", "รายละเอียดการตั้งค่าและการจัดกลุ่ม", "https://github.com/Dhanabhon/persona-swarm/blob/main/docs/configuration.md"]
    ],
    en: [
      ["lead", "Choose one decision to observe. Specify what each reviewer knows, what they can inspect and where they should stop."],
      ["h2", "Choose a product preset"],
      ["p", "Open your product folder in Codex. Choose the closest preset, such as `mobile-app` for a phone app. Initialization creates only missing files."],
      ["code", "Codex", "$persona-swarm init --preset mobile-app"],
      ["table", ["File under `.persona-swarm/`", "What to supply"], [
        ["`product.md`", "A shared task, starting point and stopping rule"],
        ["`brand.md`", "An approved promise for Brand only. Leave this blank if unavailable."],
        ["`config.yaml`", "Product version, audience, reviewer roster and scenarios"]
      ]],
      ["h2", "Write a neutral brief"],
      ["p", "For Pocket Pages, let reviewers choose a plan or decide to wait. Avoid steering them toward Plus or pointing out suspected problems."],
      ["code", "product.md", "You have one phone and want to keep a private journal.\nStart at Welcome and choose how to begin.\nExplain the cost and how to keep a recoverable copy based on the screens.\nStop before entering personal text, signing in or paying."],
      ["h2", "Match roles to the decision"],
      ["p", "Edit the corresponding sections of `.persona-swarm/config.yaml` using this example. The `personas` and `scenarios` lists replace earlier lists. Avoid duplicating keys."],
      ["code", "YAML", "version: 1\nproduct:\n  name: Pocket Pages\n  type: mobile-app\n  version: A\n  audience: People considering a private journal on one phone\n  task: Choose how to start a journal and keep a recoverable copy.\n  success: Explain the next step, cost and backup conditions.\npersonas:\n  - {type: buyer, count: 1}\n  - {type: customer, count: 1}\n  - {type: brand, count: 1}\nscenarios: [concept-validation]\nevaluation:\n  language: en"],
      ["list", ["`buyer` considers costs and terms before committing.", "`customer` checks how to start a journal and resume later.", "`brand` compares the wording with the product promise. Keep this assessment separate from customer votes."]],
      ["h2", "Check the roster and evidence"],
      ["code", "Codex", "$persona-swarm generate"],
      ["p", "Check how the roles and constraints differ. If two profiles are too similar, adjust their context before starting. Save a de-identified screen transcript as `.persona-swarm/evidence/A.md` and pass that path to the command."],
      ["code", "Codex", "$persona-swarm full --evidence .persona-swarm/evidence/A.md --preview"],
      ["note", "Before sharing evidence", "Verify that Git ignores the study data. Remove credentials, customer names and answer keys. Keep previous results out of the brief."],
      ["link", "Choose an evaluation mode", "#modes"],
      ["link", "Configuration and audience details", "https://github.com/Dhanabhon/persona-swarm/blob/main/docs/configuration.md"]
    ]
  }
};
