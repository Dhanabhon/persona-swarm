function managerGuide(lang) {
  const t = (th, en) => lang === "th" ? th : en;
  return [
    ["lead", t(
      "Manager เป็นแอปสำหรับผู้ที่อยากติดตั้งสกิลโดยไม่ต้องพิมพ์คำสั่ง เลือกใช้ Python ที่มาพร้อมแอปหรือชุดที่เตรียมไว้เองได้",
      "Manager is an optional desktop installer. Choose the Python included with the app or use an environment you already maintain."
    )],
    ["note", t("v0.8.0-dev.5 อยู่ระหว่างพัฒนา", "v0.8.0-dev.5 is in development"), t(
      "Manager รุ่นนี้ใช้สำหรับทดสอบ ยังไม่มีตัวติดตั้งรุ่นเผยแพร่ หากต้องการใช้ Persona Swarm ตอนนี้ ให้ติดตั้งด้วย npx หรือเลือกวิธีอื่นด้านล่าง",
      "This Manager build is for testing. There is no public release yet. To use Persona Swarm today, install with npx or use the manual route below."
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
        "เปิดเซสชันใหม่ในโฟลเดอร์โปรเจกต์ ส่ง `$persona-swarm doctor` ใน Codex หรือ `/persona-swarm doctor` ใน Claude Code และ Cursor ถ้าพร้อมใช้งาน ให้ใช้ชุดเดิมต่อได้เลย",
        "Open a fresh session in your project. Send `$persona-swarm doctor` in Codex or `/persona-swarm doctor` in Claude Code or Cursor. If the checks pass, keep your setup and skip Manager."
      )],
      [t("Python ที่ให้มาด้วย", "Bundled Python"), t(
        "ตัวเลือกเริ่มต้นใน Manager เก็บ Python และไลบรารีแยกไว้สำหรับบัญชีนี้ ใช้ร่วมกันหลายโปรเจกต์โดยคง Python ของระบบและ `PATH` ไว้ตามเดิม",
        "Manager’s default keeps Python and its libraries separate for your account. Projects can share this copy while system Python and `PATH` stay as they are."
      )],
      [t("Python ที่มีอยู่", "Existing Python"), t(
        "เลือกเฉพาะ Python 3.11 ขึ้นไปที่คุณเชื่อถือและมีแพ็กเกจตรงรุ่นแล้ว Manager จะเรียกใช้ไฟล์นั้นเพื่อตรวจความเข้ากันได้ ระบุพาธเต็มของไฟล์โดยไม่ใส่ `..` เครื่องหมายคำพูด หรือตัวเลือกคำสั่ง",
        "Choose a trusted Python 3.11 or newer with the required package versions already installed. Manager will run that executable to check compatibility. Enter its full path without `..`, quotes or arguments."
      )]
    ]],
    ["p", t(
      "ถ้าใช้สภาพแวดล้อมเสมือน ให้เลือกไฟล์ Python ในโฟลเดอร์ `bin` หรือ `Scripts` ของชุดนั้น หากพาธหรือลิงก์ชี้ไปยัง Python ที่ Manager ดูแล หรือคุณใช้ Python ชุดนั้นสร้าง venv ให้เลือก “Python ที่ให้มาด้วย” เพื่อให้ Manager รู้ว่ายังมี Agent ใดใช้งานอยู่",
      "For a virtual environment, choose the Python launcher in its `bin` or `Scripts` folder. If a path or link points to Manager’s own Python, or you used it to create the venv, choose Bundled Python so Manager can track which agents still need it."
    )],
    ["note", t("ตัวเรียกใช้ส่งต่อไปยัง Python อีกชุด", "Launcher forwards to another Python"), t(
      "เลือกไฟล์ Python โดยตรง เช่น `.venv/bin/python` หรือ `.venv/Scripts/python.exe` ในชุดที่เชื่อถือได้ ถ้าเลือก shim หรือ wrapper ที่เปิด Python คนละพาธ Manager จะหยุดก่อนแทนที่สกิลเดิม",
      "Select Python directly in a trusted environment, for example `.venv/bin/python` or `.venv/Scripts/python.exe`. If a shim or wrapper starts Python at a different path, Manager stops before replacing your existing skill."
    )],
    ["link", t("ให้ Codex ตรวจความพร้อม หรือเตรียมสภาพแวดล้อมแยกเอง", "Check readiness in Codex or set up your own environment"), "#project/1"],
    ["h2", t("สำหรับผู้ทดสอบ Manager", "Testing a development build")],
    ["p", t(
      "ใช้เฉพาะแพ็กเกจจากแหล่งที่คุณเชื่อถือ ตรวจระบบปฏิบัติการและซีพียูให้ตรงกับเครื่อง รายการนี้คือเป้าหมายในการทดสอบ บางเครื่องอาจต้องมีส่วนประกอบของระบบเพิ่มเติม",
      "Use only a trusted build that matches your operating system and processor. These are test targets. A device may still need additional system components."
    )],
    ["facts", [
      ["macOS 13.3+", "Apple Silicon / Intel · `.dmg`"],
      ["Windows", "x64 · NSIS `.exe` · WebView2"],
      ["Linux", "x64 · `.AppImage` / `.deb` · GTK 3 · WebKitGTK 4.1"]
    ]],
    ["p", t(
      "รุ่นทดสอบนี้ยังไม่ได้ลงนามรับรองผู้เผยแพร่ กำหนด macOS ขั้นต่ำไว้ที่ 13.3 ตามเป้าหมาย Safari 16.4 ของหน้าจอแอป ยังต้องทดสอบบนเครื่องรุ่นขั้นต่ำ หาก Windows ยังไม่มี WebView2 อาจต้องใช้อินเทอร์เน็ตเพื่อติดตั้ง ส่วน AppImage บน Linux อาจต้องใช้ FUSE",
      "These previews are unsigned. The macOS minimum of 13.3 matches the Safari 16.4 interface target. Testing on that minimum is still pending. Windows may need internet access to install WebView2. AppImage may require FUSE on Linux."
    )],
    ["p", t(
      "เลือก `TH` หรือ `EN` ที่มุมขวาบนของ Manager แอปจะจำภาษาที่เลือกล่าสุดไว้สำหรับบัญชีนี้ ภาษาของรายงานยังใช้ค่าที่ตั้งไว้ในแต่ละโปรเจกต์ หากบันทึกไม่ได้ แอปจะแจ้งว่าใช้ภาษาที่เลือกได้เฉพาะครั้งนี้",
      "Choose `TH` or `EN` at the top right of Manager. The app remembers your last choice for this account. Each project keeps its own report language. If Manager cannot save the change, a warning tells you it applies only to this session."
    )],
    ["list", [
      t("เปิดหน้า “ติดตั้ง” แล้วเลือก Agent ที่ต้องการด้วยตนเอง Manager ไม่เลือกไว้ล่วงหน้า แม้ตรวจไม่พบการตั้งค่าในเครื่อง คุณยังเลือก Agent ที่ใช้งานอยู่ได้",
        "Open Installation and select your agents. Manager leaves all boxes unchecked. Local settings provide a hint. You can select an agent even if Manager finds no settings."),
      t("เลือก Python แล้วกด “ตรวจสอบก่อนติดตั้ง” ตรวจตำแหน่งไฟล์และขนาดก่อนยืนยัน",
        "Choose Python and select Review installation. Check file locations and size before confirming."),
      t("หาก Python ที่มีอยู่ขาดแพ็กเกจ ให้ดูรายการที่ขาดแล้วเลือก “Python ที่ให้มาด้วย” เพื่อลองใหม่ Manager จะไม่ติดตั้งแพ็กเกจเพิ่มใน Python ของคุณ",
        "If your Python lacks packages, review the list and retry with Bundled Python. Manager leaves your own Python environment unchanged."),
      t("หน้า “ตรวจสอบระบบ” ตรวจเฉพาะสำเนาที่ Manager ดูแล เลือก Agent แล้วกด “เริ่มตรวจสอบ” จากนั้นเปิดเซสชันใหม่ในโฟลเดอร์ผลิตภัณฑ์",
        "Diagnostics checks only skills installed through Manager. Choose the agent and select Run diagnostics. Then open a new agent session in your product folder.")
    ]],
    ["note", t("เลือก Agent ไม่ได้เพราะมีสำเนาเดิม", "Existing copy blocking selection?"), t(
      "Manager ป้องกันการเขียนทับสำเนาเดิม ลิงก์ และไฟล์ที่แก้เอง หากต้องการเปลี่ยนจาก npx หรือการติดตั้งเอง ให้สำรองไฟล์และตรวจว่า Agent ใดใช้ไฟล์ร่วมกัน จากนั้นใช้วิธีเดิมนำออกเฉพาะสำเนาที่จะเปลี่ยน อย่าลบปลายทางของลิงก์ที่ใช้ร่วมกัน เมื่อพาธว่างแล้วให้กด “ตรวจอีกครั้ง” และเลือก Agent เอง",
      "Manager protects existing copies, links and local edits. To switch from npx or a manual setup, back up your files and check which agents share them. Use the original installation method to remove only the copy you want to replace. Keep shared link targets intact. Once the path is free, select Refresh and choose your agent."
    )],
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
      "หากต้องการใช้ Python ที่เลือกไว้ใน Manager ให้ดูว่า `manager.state` เป็น `active` หากพบ `invalid` ให้ตรวจพาธและเลือก Python ใหม่ผ่าน Manager หากตั้งใจเลือก Python ชุดอื่น ผลอาจแสดง `different_python`",
      "When using the Python you selected in Manager, look for `active` in `manager.state`. If it says `invalid`, check the path and reselect Python in Manager. An intentional override can show `different_python`."
    )],
    ["p", t(
      "การตรวจในเครื่องไม่เรียก AI และยังยืนยันไม่ได้ว่า Agent เปิดผู้ประเมินแยกกันได้ ให้ตรวจอีกครั้งในเซสชันจริงก่อนเริ่มประเมิน",
      "The local check starts no AI review. Confirm independent worker availability in the active agent session before evaluating."
    )],
    ["note", t("หากใช้ Terminal", "If you use a terminal"), t(
      "ใช้ `-BEs -X utf8` หลังชื่อไฟล์ Python ทุกครั้งที่เรียกสคริปต์ในสกิลที่ Manager ดูแล เพื่อป้องกันการเขียนไฟล์แคช เมื่อพบแคชเดิมที่ตรวจสอบได้ Manager จะแยกเก็บไว้ใน `bytecode-backups` ก่อนตรวจระบบหรือย้ายสำเนา หากยังพบว่าไฟล์เปลี่ยน ให้สำรองและตรวจสิ่งที่แก้ไว้ก่อน",
      "Keep `-BEs -X utf8` after the Python executable when running scripts in a managed copy. The flags prevent bytecode writes. Manager sets aside recognized old caches in `bytecode-backups` before diagnostics or file moves. If the skill still appears modified, back up and inspect your edits."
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
      "ตรวจเวอร์ชันและพาธ Python ของสำเนาสำรองแยกตาม Agent ถ้า Python เดิมหายไป ให้คืนชุดที่เชื่อถือได้ไว้ที่พาธเดิมแล้วกด “ตรวจอีกครั้ง” ก่อนย้อนกลับ ให้ยืนยันเฉพาะเมื่อเชื่อถือ Python ภายนอกทุกพาธที่แสดง หากข้อมูลเปลี่ยน ให้ตรวจรายการใหม่",
      "Review the backup version and Python path for each agent. If the previous Python is missing, put the trusted environment back at its original path and select Refresh. Confirm only if you trust every external Python shown. Review the list again if it changes."
    )],
    ["note", t("ลบไฟล์ยังไม่ครบ", "Cleanup paused"), t(
      "การเปลี่ยนแปลงอาจบันทึกแล้วแต่ยังมีไฟล์ค้าง ให้เก็บบันทึกไว้ ปิดแอปที่ใช้ไฟล์ตามพาธที่แสดง ตรวจสิทธิ์ แล้วกด “ลองอีกครั้ง” หรือเปิด Manager ใหม่ หากพบไฟล์ที่แก้ไขหรือเพิ่มเอง ให้หยุดและสำรองข้อมูลก่อน",
      "The change may already be recorded while some files remain. Keep the records, close apps using the listed files, check permissions and select Try again or reopen Manager. If you find edited or added files, stop and back them up first."
    )],
    ["note", t("หากแอปปิดกลางคัน", "If an update was interrupted"), t(
      "เปิด Manager อีกครั้งเพื่อให้แอปตรวจและกู้คืนรายการที่ค้างอยู่ แล้วตรวจสอบระบบก่อนใช้งาน หากแอปไม่สามารถยืนยันได้ว่าไฟล์ใดปลอดภัย ให้หยุดและเก็บทั้งโฟลเดอร์สกิลและข้อมูลของ Manager ไว้ ตรวจสำเนาสำรองก่อนลองใหม่ เก็บ `pending.json`, `inventory.json` และไฟล์ที่ใช้กู้คืนไว้ให้ครบ",
      "Reopen Manager so it can check and recover the pending operation. Run Diagnostics before continuing. If Manager cannot determine which files are safe to restore, stop and preserve both the skill folder and Manager’s data folder. Check backups before retrying. Keep `pending.json`, `inventory.json` and all recovery files intact."
    )],
    ["link", t("ตำแหน่งข้อมูล Manager และวิธีกู้คืน", "Find Manager data and recovery steps"), "#help/6"],
    ["p", t(
      "“ถอนการติดตั้ง” จะลบเฉพาะสำเนาที่เลือกซึ่ง Manager ดูแลและยังไม่ถูกแก้ไข รวมถึงสำเนาสำรองและ Python ของ Manager ที่ไม่มีการใช้งานแล้ว โดยเก็บ Python ของคุณและโฟลเดอร์ `.persona-swarm/` ของโปรเจกต์ไว้ ตรวจรายการก่อนยืนยัน หากติดตั้งสกิลผ่าน npx หรือคัดลอกเอง ให้จัดการด้วยวิธีเดิม",
      "Review the list before confirming Remove. This deletes the selected unmodified managed copies, their backups and any unused managed runtime. Your own Python and each project’s `.persona-swarm/` directory stay in place. For npx or manual installations, use the original installation method."
    )]
  ];
}
