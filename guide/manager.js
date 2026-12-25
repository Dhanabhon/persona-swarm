function managerGuide(lang) {
  const t = (th, en) => lang === "th" ? th : en;
  return [
    ["lead", t(
      "Manager เป็นแอปสำหรับผู้ที่อยากติดตั้งสกิลโดยไม่ต้องพิมพ์คำสั่ง เลือกใช้ Python ที่มาพร้อมแอปหรือชุดที่เตรียมไว้เองได้",
      "Manager is an optional desktop installer. Choose the Python included with the app or use an environment you already maintain."
    )],
    ["note", t("v0.8.0 อยู่ระหว่างพัฒนา", "v0.8.0 is in development"), t(
      "ยังไม่มีตัวติดตั้ง Manager ให้ดาวน์โหลด ตอนนี้ติดตั้ง Persona Swarm ด้วย npx หรือเลือกวิธีอื่นด้านล่างได้ หากติดตั้งไว้แล้ว ใช้ชุดเดิมต่อได้เลย",
      "There is no published Manager installer yet. To use Persona Swarm today, install with npx or use the manual route below. You can keep an existing setup."
    )],
    ["link", t("ติดตั้งสกิลแบบ Global ด้วย npx", "Install the skill globally with npx"), "#install"],
    ["link", t("ติดตั้งในโปรเจกต์เดียว", "Install for one project"), "#install/3"],
    ["link", t("ใช้ไฟล์ ZIP หรือ install.py", "Use a ZIP or install.py"), "https://github.com/Dhanabhon/persona-swarm/blob/main/docs/installation.md"],
    ["h2", t("ทำไมต้องใช้ Python?", "Why Python?")],
    ["p", t(
      "AI Agent เช่น Codex ทำหน้าที่จำลองผู้ใช้ ส่วน Python ใช้ `PyYAML` อ่านการตั้งค่าและ `jsonschema` ตรวจรูปแบบคำตอบ จากนั้นคำนวณคะแนน เปรียบเทียบผล และสร้างรายงานในเครื่อง คุณไม่ต้องเขียนโค้ด Python เอง",
      "Your AI agent, such as Codex, simulates the reviewers. Python uses `PyYAML` to read settings and `jsonschema` to check the structure of their responses. It calculates scores, compares runs and builds local reports. You do not need to write Python."
    )],
    ["facts", [
      [t("สกิลที่ติดตั้งไว้แล้ว", "Existing skill"), t(
        "ลองส่ง `$persona-swarm doctor` ในโปรเจกต์ก่อน หาก Python และแพ็กเกจพร้อมแล้ว ให้ใช้ชุดเดิมได้ ข้ามการติดตั้ง Manager ได้เลย",
        "Try `$persona-swarm doctor` in your project first. Reuse a working environment. You can skip Manager."
      )],
      [t("Python ที่ให้มาด้วย", "Bundled Python"), t(
        "ตัวเลือกเริ่มต้นใน Manager เก็บ Python และไลบรารีแยกไว้สำหรับบัญชีนี้ ใช้ร่วมกันหลายโปรเจกต์โดยคง Python ของระบบและ `PATH` ไว้ตามเดิม",
        "Manager’s default keeps Python and its libraries separate for your account. Projects can share this copy while system Python and `PATH` stay as they are."
      )],
      [t("Python ที่มีอยู่", "Existing Python"), t(
        "เลือกเฉพาะ Python 3.11 ขึ้นไปที่คุณเชื่อถือและมีแพ็กเกจตรงรุ่นแล้ว Manager จะเรียกใช้ไฟล์นั้นเพื่อตรวจความเข้ากันได้ ระบุพาธเต็มของไฟล์โดยไม่ใส่เครื่องหมายคำพูดหรือตัวเลือกคำสั่ง",
        "Choose a trusted Python 3.11 or newer with the required package versions already installed. Manager will run that executable to check compatibility. Enter its full path without quotes or arguments."
      )]
    ]],
    ["link", t("ให้ Codex ตรวจความพร้อม หรือเตรียมสภาพแวดล้อมแยกเอง", "Check readiness in Codex or set up your own environment"), "#project/1"],
    ["h2", t("สำหรับผู้ทดสอบ Manager", "Testing a development build")],
    ["p", t(
      "ใช้เฉพาะแพ็กเกจจากแหล่งที่คุณเชื่อถือ ตรวจระบบปฏิบัติการและซีพียูให้ตรงกับเครื่อง รายการนี้คือเป้าหมายในการทดสอบ บางเครื่องอาจต้องมีส่วนประกอบของระบบเพิ่มเติม",
      "Use only a trusted build that matches your operating system and processor. These are test targets. A device may still need additional system components."
    )],
    ["facts", [
      ["macOS", "Apple Silicon / Intel · `.dmg`"],
      ["Windows", "x64 · NSIS `.exe`"],
      ["Linux", "x64 · `.AppImage` / `.deb`"]
    ]],
    ["list", [
      t("เปิดหน้า “ติดตั้ง” แล้วเลือก Agent ที่คุณใช้งาน สถานะ “ตรวจพบ” เป็นข้อมูลเบื้องต้นเท่านั้น คุณต้องมี Agent ที่พร้อมใช้งานอยู่แล้ว",
        "Open Installation and select your agents. Detection is a hint. You still need a working AI agent."),
      t("เลือก Python แล้วกด “ตรวจสอบก่อนติดตั้ง” ดูตำแหน่งไฟล์และขนาดก่อนยืนยัน หากพบสำเนาเดิมจากวิธีอื่นหรือไฟล์ที่แก้เอง ให้หยุดตรวจสอบก่อน",
        "Choose Python and select Review installation. Check file locations and size before confirming. If a copy from another installer or edited files already exist, pause and inspect them."),
      t("เมื่อติดตั้งแล้ว เปิดหน้า “ตรวจสอบระบบ” เลือก Agent และกด “เริ่มตรวจสอบ” จากนั้นเปิดเซสชันใหม่ในโฟลเดอร์ผลิตภัณฑ์",
        "After installation, open Diagnostics, choose the agent and select Run diagnostics. Then open a new agent session in your product folder.")
    ]],
    ["p", t(
      "Manager ติดตั้งสกิลแยกตาม Agent สำหรับบัญชีปัจจุบันเท่านั้น ตรวจว่าพาธตรงกับรายการด้านล่าง โดย `~` คือโฟลเดอร์หลักของบัญชีคุณ",
      "Manager installs a separate skill copy for each selected agent under your account. Check these paths before confirming. The `~` stands for your home folder."
    )],
    ["facts", [
      ["Codex", "`~/.agents/skills/persona-swarm`"],
      ["Claude Code", "`~/.claude/skills/persona-swarm`"],
      ["Cursor", "`~/.cursor/skills/persona-swarm`"]
    ]],
    ["h2", t("ตรวจว่าใช้สกิลและ Python ชุดใด", "Check the active skill and Python")],
    ["code", "Codex", "$persona-swarm doctor"],
    ["p", t(
      "ตรวจพาธ `skill` และ `python` ให้ตรงกับที่เลือก โดยเฉพาะเมื่อมีหลายสำเนา ใช้ Python ที่คุณระบุเองก่อน ถัดมาคือ `.persona-swarm/.venv` ที่คุณเลือกและเชื่อถือ แล้วจึงใช้ `manager-runtime.json` จากสกิลที่ Manager ติดตั้งในบัญชีนี้ ห้ามใช้พาธ Python จากไฟล์ชื่อนี้ในโปรเจกต์",
      "Check the `skill` and `python` paths, especially if several copies exist. Use the interpreter you explicitly selected first, then a trusted project `.persona-swarm/.venv` if chosen. The next option is the path in `manager-runtime.json` from a trusted Manager installation under your account. Never run Python from a path supplied by a project's copy of this file."
    )],
    ["p", t(
      "การตรวจในเครื่องไม่เรียก AI และยังยืนยันไม่ได้ว่า Agent เปิดผู้ประเมินแยกกันได้ ให้ตรวจอีกครั้งในเซสชันจริงก่อนเริ่มประเมิน",
      "The local check starts no AI review. Confirm independent worker availability in the active agent session before evaluating."
    )],
    ["note", t("ข้อมูลที่ใช้ประเมิน", "Your study data"), t(
      "เก็บโจทย์ หลักฐาน และผลประเมินใน `.persona-swarm/` ของแต่ละโปรเจกต์ ตรวจว่า Git ละเว้นข้อมูลเหล่านี้ ลบข้อมูลส่วนตัวและความลับก่อนส่งให้ AI การใช้ข้อมูลระหว่างประเมินขึ้นอยู่กับผู้ให้บริการ Agent ของคุณ",
      "Keep briefs, evidence and runs in each project’s `.persona-swarm/` directory. Check that Git ignores the data. Remove personal details and secrets before sharing with AI. Your agent provider’s policies apply during evaluation."
    )],
    ["link", t("พร้อมแล้ว ตั้งโจทย์ใน Codex", "Ready? Define your task in Codex"), "#project/2"],
    ["link", t("แก้ปัญหาการติดตั้ง", "Troubleshoot setup"), "#help"],
    ["h2", t("อัปเดต ย้อนกลับ หรือถอนการติดตั้ง", "Update, restore or remove")],
    ["p", t(
      "กด “ดูรุ่นที่เผยแพร่” เพื่อดู GitHub Releases ด้วยตนเอง Manager ไม่ตรวจออนไลน์อัตโนมัติ การติดตั้งสกิลซ้ำผ่าน Manager จะเก็บสำเนาก่อนหน้าไว้หนึ่งรุ่น หากต้องการคืนค่า ให้เปิดหน้า “จัดการสกิล” แล้วเลือก “ย้อนกลับ” เมื่อมีสำเนาสำรอง",
      "Choose View releases to open GitHub Releases manually. Manager does not check online automatically. Reinstalling a managed skill keeps one previous copy. In Manage skills, select Restore when a backup is available."
    )],
    ["p", t(
      "“ถอนการติดตั้ง” จะลบเฉพาะสำเนาที่เลือกซึ่ง Manager ดูแลและยังไม่ถูกแก้ไข รวมถึงสำเนาสำรองและ Python ของ Manager ที่ไม่มีการใช้งานแล้ว โดยเก็บ Python ของคุณและโฟลเดอร์ `.persona-swarm/` ของโปรเจกต์ไว้ ตรวจรายการก่อนยืนยัน หากติดตั้งสกิลผ่าน npx หรือคัดลอกเอง ให้จัดการด้วยวิธีเดิม",
      "Review the list before confirming Remove. This deletes the selected unmodified managed copies, their backups and any unused managed runtime. Your own Python and each project’s `.persona-swarm/` directory stay in place. For npx or manual installations, use the original installation method."
    )]
  ];
}
