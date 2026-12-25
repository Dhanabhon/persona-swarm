// The screenshots and scores below come from the public Pocket Pages walkthrough.
const validationChapters = {
  reports: {
    th: [
      ['lead', 'เริ่มจากคำตัดสินและหลักฐานที่ยังขาด แล้วค่อยดูคะแนนเพื่อเลือกสิ่งที่ควรแก้ก่อน'],
      ['h2', 'เปิดผลของรอบที่ต้องการ'],
      ['p', 'เปิดโฟลเดอร์ `.persona-swarm/runs/<run-id>/` ในโปรเจกต์ที่ประเมิน ใช้รหัสรอบที่ได้หลังจบงาน ไฟล์ที่มีขึ้นอยู่กับการตั้งค่าเอาต์พุต'],
      ['table', ['ไฟล์', 'ใช้ดูอะไร'], [
        ['SUMMARY.md', 'คำตัดสิน จำนวนงานที่เสร็จ และความเสี่ยงหลัก'],
        ['REPORT.md', 'เหตุผลของแต่ละบทบาท จุดที่เห็นต่าง และหลักฐานอ้างอิง'],
        ['DASHBOARD.html', 'เปิดในเบราว์เซอร์เพื่อค้นหา กรอง และดูคะแนนรายด้าน'],
        ['BACKLOG.md', 'ประเด็นเรียงตามลำดับความสำคัญ วิธีแก้ และเกณฑ์ตรวจรับ']
      ]],
      ['p', 'หากต้องการสร้างรายงานซ้ำจากข้อมูลที่บันทึกไว้ ให้แทนรหัสตัวอย่างด้วยรหัสรอบจริง คำสั่งนี้ไม่เรียกผู้ประเมินเพิ่ม'],
      ['code', 'Codex', '$persona-swarm report --run 2026-12-21_001'],
      ['h2', 'อ่านคำตัดสินก่อนคะแนน'],
      ['table', ['คำตัดสิน', 'สิ่งที่ควรทำต่อ'], [
        ['NO-GO', 'หยุดและจัดการปัญหาร้ายแรงระดับ P0 ที่ยืนยันแล้ว'],
        ['INCONCLUSIVE', 'ตรวจงานที่ไม่ครบหรือหลักฐานสำคัญที่ขาด แล้วเก็บข้อมูลเพิ่ม'],
        ['CONDITIONAL GO', 'จัดการปัญหาสำคัญหรือภารกิจที่ไม่ผ่านตามเกณฑ์ แล้วทดสอบซ้ำ'],
        ['GO', 'ไปต่อได้ภายในขอบเขตที่ตรวจแล้ว ระบุส่วนที่ยังไม่ได้ทดสอบไว้ด้วย']
      ]],
      ['p', 'ระบบเฉลี่ยคะแนนรายด้านภายในแต่ละ Persona ก่อน แล้วเฉลี่ยข้าม Persona ที่ให้คะแนนได้ จากนั้นถ่วงน้ำหนักเฉพาะด้านที่มีข้อมูล `N/A` หมายถึงไม่มีคะแนนที่ใช้ได้ ส่วนศูนย์ต้องมีหลักฐานว่าไม่ผ่าน'],
      ['h2', 'ตัวอย่างจาก Pocket Pages'],
      ['p', 'ในตัวอย่างแอปบันทึกสมมติ ผู้ประเมิน AI สามรายอ่านข้อความของหน้าจอ รุ่น B ได้ 8.20/10 และคำตัดสิน `INCONCLUSIVE` แม้หน้าราคาจะบอกวันต่ออายุและวิธียกเลิกแล้ว แต่ยังไม่มีหลักฐานว่ากู้บันทึกคืนได้เมื่อโทรศัพท์หาย'],
      ['image', 'pocket-pages-scores.png', 'คะแนนของ Pocket Pages รุ่น B เมื่อเปิดรายละเอียดหลักฐานด้านราคา'],
      ['note', 'เลือกงานถัดไป', 'ลองกู้บันทึกสมมติบนอุปกรณ์อีกเครื่องแยกต่างหาก เก็บขั้นตอนและผลที่เห็นจริงก่อนสรุปว่ากู้ข้อมูลสำเร็จ'],
      ['link', 'ดูรายงานตัวอย่างฉบับเต็ม', 'https://github.com/Dhanabhon/persona-swarm/blob/main/docs/example-output.md']
    ],
    en: [
      ['lead', 'Read the verdict and the evidence gaps first. Use the scores to decide what to investigate next.'],
      ['h2', 'Open the right run'],
      ['p', 'In the evaluated project, open `.persona-swarm/runs/<run-id>/` using the ID returned when the run finished. Your output settings determine which files appear.'],
      ['table', ['File', 'What to look for'], [
        ['SUMMARY.md', 'Verdict, completed assignments and main risk'],
        ['REPORT.md', 'Reasons, disagreements and supporting observations by role'],
        ['DASHBOARD.html', 'Open locally in a browser to search, filter and inspect scores'],
        ['BACKLOG.md', 'Prioritized findings, suggested changes and acceptance criteria']
      ]],
      ['p', 'To regenerate the report from saved records, replace the example ID with your own. This command starts no additional reviewers.'],
      ['code', 'Codex', '$persona-swarm report --run 2026-12-21_001'],
      ['h2', 'Interpret the verdict'],
      ['table', ['Verdict', 'What to do next'], [
        ['NO-GO', 'Stop and address the confirmed critical P0 issue.'],
        ['INCONCLUSIVE', 'Check for incomplete work or missing critical evidence. Gather what is missing.'],
        ['CONDITIONAL GO', 'Address major issues or failed tasks against their criteria, then retest.'],
        ['GO', 'Proceed within the tested scope. Keep untested areas visible.']
      ]],
      ['p', 'For each dimension, the system averages across tasks per persona, then across personas with ratings. The overall score weights only dimensions with data. `N/A` means no usable rating. A zero requires evidence of failure.'],
      ['h2', 'Example from Pocket Pages'],
      ['p', 'Three AI reviewers read screen descriptions for a fictional journal app. Version B scored 8.20/10 with an `INCONCLUSIVE` verdict. The pricing screen explains renewal and cancellation, but there is still no evidence that someone can recover a journal after losing a phone.'],
      ['image', 'pocket-pages-scores.png', 'Pocket Pages version B with the pricing evidence expanded'],
      ['note', 'Next check', 'Try restoring a fictional journal on a second device in a separate test. Record the steps and the observed result before claiming recovery worked.'],
      ['link', 'Read the full example report', 'https://github.com/Dhanabhon/persona-swarm/blob/main/docs/example-output.md']
    ]
  },
  retest: {
    th: [
      ['lead', 'ใช้ Persona ชุดเดิมเพื่อเทียบรุ่น A กับ B ให้ผู้ประเมินแต่ละรายเริ่มในบริบทใหม่โดยไม่เห็นคำตอบเดิม'],
      ['h2', 'เตรียมรุ่น A และ B ในโปรเจกต์จริง'],
      ['p', 'เปิดโฟลเดอร์โปรเจกต์เดิมใน Codex หากประเมินรุ่น A เสร็จแล้ว ให้ใช้ `run_id` ของรอบนั้นและข้ามคำสั่งแรกได้เลย'],
      ['link', 'ตั้งค่าโปรเจกต์จริงครั้งแรก', '#project'],
      ['link', 'ข้ามไปที่คำสั่งสำหรับเดโม Pocket Pages', '#retest/5'],
      ['p', 'หากยังไม่มีรอบอ้างอิง ให้บันทึกหลักฐานรุ่น A ที่ลบข้อมูลส่วนตัวแล้วใน `.persona-swarm/evidence/A.md` แล้วส่งคำสั่งนี้ใน Codex'],
      ['code', 'Codex', '$persona-swarm quick --evidence .persona-swarm/evidence/A.md --language th'],
      ['p', 'เก็บไฟล์ A ไว้ตามเดิม หลังปรับปรุงผลิตภัณฑ์ ให้บันทึกหลักฐานใหม่ใน `.persona-swarm/evidence/B.md` ด้วยวิธีเดียวกันและระบุจุดตรวจเดิมให้เทียบกันได้ การเปลี่ยนชื่อไฟล์อย่างเดียวไม่พอ'],
      ['h2', 'ทดสอบซ้ำโดยไม่ชี้นำ'],
      ['p', 'แทน `2026-12-21_001` ด้วยรหัสของรอบ A ระบบจะใช้โปรไฟล์ งาน เกณฑ์ให้คะแนน น้ำหนัก และระดับการลดอคติเดิม พยายามใช้โมเดลและสภาพแวดล้อมเดิมด้วย'],
      ['code', 'Codex', '$persona-swarm retest --baseline 2026-12-21_001 --product-version B --evidence .persona-swarm/evidence/B.md'],
      ['note', 'ก่อนเริ่ม', 'งดส่งรายงานเดิม รายการแก้ไข หรือผลที่คาดหวังให้ผู้ประเมิน หากเปลี่ยนโจทย์หรือเกณฑ์ ให้เริ่มรอบอ้างอิงใหม่'],
      ['h2', 'อ่านความเปลี่ยนแปลง'],
      ['p', 'ดูส่วนเปรียบเทียบใน Dashboard ของรุ่น B หากต้องการเทียบรอบที่บันทึกไว้โดยไม่เรียก AI เพิ่ม ให้แทนรหัสทั้งสองตามลำดับเก่าไปใหม่'],
      ['code', 'Codex', '$persona-swarm compare 2026-12-21_001 2026-12-22_001'],
      ['image', 'pocket-pages-retest.png', 'Pocket Pages จาก 6.10 เป็น 8.20 คะแนน ด้านราคาเพิ่มจาก 5 เป็น 10 เส้นประคือ A เส้นทึบคือ B'],
      ['p', 'กราฟเทียบเฉพาะคะแนนที่จับคู่ได้ ช่องว่างหมายถึงเปรียบเทียบไม่ได้ ตรวจสถานะรายข้อด้วย แม้คะแนนดีขึ้น ประเด็นเดิมอาจยังขาดผลตรวจโดยตรง'],
      ['table', ['สถานะ', 'ความหมาย'], [
        ['resolved', 'ทุกคู่ Persona และโจทย์ที่เคยพบปัญหาผ่านเกณฑ์เดิมที่จุดเดิมโดยไม่มีหลักฐานขัดแย้ง'],
        ['persists', 'ปัญหายังอยู่หรือจุดตรวจเดิมยังไม่ผ่าน'],
        ['regressed', 'ปัญหารุนแรงขึ้นหรือกลับมาหลังเคยตรวจผ่าน'],
        ['new', 'เพิ่งพบปัญหาที่จับคู่กับประเด็นเดิมไม่ได้'],
        ['unverified', 'ยังไม่ได้ตรวจซ้ำในเงื่อนไขที่เทียบกันได้ครบ']
      ]],
      ['h2', 'ควรใช้กลุ่มใหม่เมื่อไร'],
      ['list', [
        'วัดความผันผวนแบบ A/A โดยรันคำสั่งประเมินเดิมกับ A ซ้ำในบริบทใหม่ ตรวจให้โปรไฟล์และโมเดลตรงกัน ใช้คำสั่งเดิมเพราะ retest ต้องมีหลักฐานที่เปลี่ยนไป',
        'หากอยากรู้ว่าผลยังเหมือนเดิมกับกลุ่มอื่นหรือไม่ ให้จัด Persona ชุดใหม่ที่มีสัดส่วนบทบาทใกล้เคียง ตรวจว่าโปรไฟล์ต่างจริง แล้วแยกรายงานจากผลแบบจับคู่',
        'หากต้องการรู้ว่าคนใช้งานได้ดีขึ้นหรือไม่ ให้ทดสอบกับผู้ใช้จริงแยกต่างหาก'
      ]],
      ['link', 'วางแผนวัดผลกับผู้ใช้จริง', '#impact'],
      ['h2', 'เฉพาะเดโม Pocket Pages (เลือกทำได้)'],
      ['p', 'เปิดโฟลเดอร์ `pocket-pages-demo` แยกจากโปรเจกต์จริง ไฟล์ตัวอย่าง `A.md` และ `B.md` อยู่ที่ระดับบนสุดของโฟลเดอร์นี้ หากยังไม่ได้ประเมินรุ่น A ให้ใช้ `full` สำหรับสามบทบาทที่เดโมกำหนดไว้'],
      ['link', 'เตรียมเดโม Pocket Pages', '#demo'],
      ['code', 'Codex', '$persona-swarm full --evidence A.md --language th'],
      ['p', 'แทน `2026-12-21_001` ด้วยรหัสรอบ A ของเดโม แล้วทดสอบรุ่น B ในโฟลเดอร์เดิม'],
      ['code', 'Codex', '$persona-swarm retest --baseline 2026-12-21_001 --product-version B --evidence B.md'],
      ['link', 'อ่านผลเปรียบเทียบ', '#retest/3']
    ],
    en: [
      ['lead', 'Keep the same personas to compare A with B. Give each reviewer a fresh context with no prior answers.'],
      ['h2', 'Prepare versions A and B in your project'],
      ['p', 'Open the same product folder in Codex. If you already completed an evaluation of A, use its `run_id` and skip the first command.'],
      ['link', 'Set up your first project', '#project'],
      ['link', 'Jump to the Pocket Pages demo commands', '#retest/5'],
      ['p', 'If you need a baseline, save de-identified evidence for A in `.persona-swarm/evidence/A.md` and send this prompt in Codex.'],
      ['code', 'Codex', '$persona-swarm quick --evidence .persona-swarm/evidence/A.md --language en'],
      ['p', 'Preserve A. After changing your product, capture fresh evidence in `.persona-swarm/evidence/B.md` using the same method and stable locations for each check. Renaming an unchanged file is insufficient.'],
      ['h2', 'Run a blind retest'],
      ['p', 'Replace `2026-12-21_001` with the ID for A. The retest inherits the profiles, assignments, rubric, weights and bias level. Keep the model and environment consistent as well.'],
      ['code', 'Codex', '$persona-swarm retest --baseline 2026-12-21_001 --product-version B --evidence .persona-swarm/evidence/B.md'],
      ['note', 'Before you start', 'Keep the previous report, change list and expected outcome away from reviewers. Start a new baseline if you change the task or criteria.'],
      ['h2', 'Read the change'],
      ['p', 'Open Comparison in the dashboard for B. To compare saved runs without additional AI reviewers, substitute both IDs below in order from older to newer.'],
      ['code', 'Codex', '$persona-swarm compare 2026-12-21_001 2026-12-22_001'],
      ['image', 'pocket-pages-retest.png', 'Pocket Pages rose from 6.10 to 8.20 overall and from 5 to 10 on pricing. The dashed line shows A and the solid line shows B.'],
      ['p', 'Only matched ratings contribute to the chart. Gaps indicate unavailable comparisons. Check each finding separately. An improved rating can still leave a specific issue unverified.'],
      ['table', ['Status', 'Meaning'], [
        ['resolved', 'Every affected persona and task passed the same check at the same location with no contrary evidence.'],
        ['persists', 'The issue remains or the original check still fails.'],
        ['regressed', 'The issue became more severe or returned after a documented pass.'],
        ['new', 'A newly observed problem has no matching earlier issue.'],
        ['unverified', 'Comparable checks do not cover the original affected path.']
      ]],
      ['h2', 'When to use another group'],
      ['list', [
        'For an A/A stability check, repeat the original command on A in fresh contexts. Verify the profiles and model match. Use the original evaluation command because retest requires changed evidence.',
        'To check whether findings carry over to another group, assemble new profiles with a similar role mix. Verify that the profiles differ and report this run separately from the matched comparison.',
        'To learn whether the change helps people, run a separate study with real users.'
      ]],
      ['link', 'Plan a real-user study', '#impact'],
      ['h2', 'Pocket Pages demo only (optional)'],
      ['p', 'Open the separate `pocket-pages-demo` folder. Its sample files `A.md` and `B.md` sit at the top level. If you have yet to evaluate A, use `full` to run the three roles configured for this demo.'],
      ['link', 'Set up the Pocket Pages demo', '#demo'],
      ['code', 'Codex', '$persona-swarm full --evidence A.md --language en'],
      ['p', 'Replace `2026-12-21_001` with the ID of the demo’s A run. Test B in the same demo folder.'],
      ['code', 'Codex', '$persona-swarm retest --baseline 2026-12-21_001 --product-version B --evidence B.md'],
      ['link', 'Read the comparison', '#retest/3']
    ]
  },
  impact: {
    th: [
      ['lead', 'แยกสามคำถามออกจากกัน คนพบปัญหานี้จริงไหม ทีมแก้ไขอะไร และหลังแก้แล้วคนทำงานสำเร็จมากขึ้นไหม'],
      ['h2', 'ลงทะเบียนคำแนะนำก่อนเริ่มแก้'],
      ['p', 'สร้างตารางส่วนตัวใน `.persona-swarm/` ของโปรเจกต์ ตรวจว่า Git ละเว้นโฟลเดอร์นี้ ใช้หนึ่งแถวต่อคำแนะนำ ระบุรหัสรอบคู่กับรหัสข้อค้นพบ เพราะรหัสอย่าง PS-001 ใช้ซ้ำข้ามรอบได้'],
      ['table', ['รายการที่บันทึก', 'ตัวอย่างแผนสำหรับ Pocket Pages'], [
        ['การเปลี่ยนแปลง', 'แสดงวันที่และยอดเรียกเก็บครั้งแรกก่อนเริ่มทดลองใช้'],
        ['กลุ่มและช่วงเวลา', 'ผู้ใช้ใหม่ที่เห็นข้อเสนอครั้งแรกในการใช้งานครั้งแรก'],
        ['ผลหลักที่คาด', 'สัดส่วนผู้ตอบวันที่และยอดได้ถูกทั้งคู่โดยไม่ขอคำใบ้เพิ่มขึ้น คิดจากทุกคนที่ได้รับโจทย์'],
        ['ผลเสียที่เฝ้าระวัง', 'ติดตามการเลิกทำและความเข้าใจผิดเรื่องการยกเลิก'],
        ['เกณฑ์ตัดสิน', 'กำหนดผลดีขั้นต่ำ ขอบเขตผลเสียที่ยอมรับได้ และเกณฑ์เฝ้าระวังจากข้อมูลตั้งต้นก่อนเปิดรุ่น B']
      ]],
      ['h2', 'ตรวจข้อค้นพบและทดสอบการแก้ไข'],
      ['list', [
        'ขอความยินยอม ให้ผู้เข้าร่วมลอง A ด้วยโจทย์ที่ไม่บอกวิธีทำ ให้ผู้สังเกตจดปัญหาแยกกันก่อนเห็นรายงาน AI แล้วจับคู่ตามขั้นตอนและสาเหตุ',
        'บันทึกสิ่งที่แก้จริง เวอร์ชัน และวันที่เริ่มใช้ หากทำ A/B ให้สุ่มผู้ใช้ใหม่เห็น A หรือ B คนละแบบในช่วงเดียวกัน เปลี่ยนทีละจุดเพื่อลดความสับสนเรื่องสาเหตุ',
        'กำหนดขนาดกลุ่ม ระยะเวลา วิธีกำหนดช่วงความเชื่อมั่น และกติกาหยุดล่วงหน้า แสดงจำนวนที่สำเร็จต่อจำนวนที่ได้รับโจทย์ในแต่ละกลุ่ม พร้อมจำนวนที่เลิกทำและข้อมูลที่ขาด'
      ]],
      ['p', 'คำนวณอัตราของ B ลบด้วยอัตราของ A เป็นจุดเปอร์เซ็นต์ พร้อมช่วงความเชื่อมั่น ถ้าเป้าหมายคือการลดข้อผิดพลาด ให้กลับทิศผลต่างและขอบเขตช่วงก่อนตัดสิน เพื่อให้ค่าบวกหมายถึงดีขึ้น'],
      ['h2', 'บันทึกผลกระทบแยกจากผล AI'],
      ['table', ['สถานะ', 'เกณฑ์พิจารณา'], [
        ['untested', 'ยังไม่มีการทดสอบผลต่อผู้ใช้แยกต่างหาก'],
        ['harmful', 'ยืนยันแล้วว่าเกินเกณฑ์เฝ้าระวัง หรือช่วงผลทั้งหมดแย่เกินขอบเขตที่ยอมรับได้'],
        ['validated', 'ผลการทดลองแบบสุ่มที่ตรวจแล้วมีช่วงผลทั้งหมดถึงเกณฑ์ผลดีขั้นต่ำ และผ่านเกณฑ์เฝ้าระวัง'],
        ['no_meaningful_effect', 'ผลการทดลองแบบสุ่มที่ตรวจแล้วอยู่ภายในช่วงที่ถือว่าเปลี่ยนแปลงน้อยทั้งช่วง และผ่านเกณฑ์เฝ้าระวัง'],
        ['inconclusive', 'มีข้อมูลแต่ยังตัดสินไม่ได้ เช่น ช่วงความเชื่อมั่นกว้าง หรือมีเพียงผลนำร่อง']
      ]],
      ['p', 'รายงานจำนวนที่ทดสอบต่อข้อเสนอทั้งหมด และจำนวนที่ได้ผลต่อจำนวนที่ทดสอบ รวมกรณีที่ยังสรุปไม่ได้ไว้ในตัวหารหลัง หากยังไม่ได้ทดสอบเลย ให้แสดงอัตราได้ผลเป็น N/A'],
      ['note', 'การตีความ', 'ผลนำร่องและการเทียบก่อนกับหลังช่วยชี้จุดที่ควรตรวจเพิ่ม แต่ยังยืนยันสาเหตุไม่ได้ การที่ AI รายงานว่าแก้แล้วก็ยังไม่ยืนยันผลต่อผู้ใช้'],
      ['h2', 'ตรวจว่าเครื่องมือที่ใช้รองรับอะไร'],
      ['p', 'รุ่นเผยแพร่ v0.7.2 ใช้ตารางติดตามด้วยตนเอง คำสั่ง `impact` อยู่ระหว่างพัฒนา หากใช้สำเนาซอร์สโค้ด ให้ตรวจรายการคำสั่งจากโฟลเดอร์รากของ repo และใช้คำสั่งนี้เฉพาะเมื่อปรากฏในรายการ'],
      ['code', 'Terminal', 'python skills/persona-swarm/scripts/swarm.py --help'],
      ['link', 'อ่านขั้นตอนการทดสอบซ้ำ', '#retest']
    ],
    en: [
      ['lead', 'Keep three questions separate. Did people encounter the problem? What did the team change? Did more people complete the task afterward?'],
      ['h2', 'Register the recommendation before implementation'],
      ['p', 'Keep a private table inside the project’s `.persona-swarm/` directory. Verify Git ignores it. Use one row per recommendation and pair each finding ID with its run ID because labels such as PS-001 repeat across runs.'],
      ['table', ['What to record', 'Example plan for Pocket Pages'], [
        ['Change', 'Show the first charge date and amount before the trial starts.'],
        ['Population and window', 'New users seeing the offer for the first time in their first session.'],
        ['Expected outcome', 'Increase the share of all assigned users who identify both the date and amount without hints.'],
        ['Guardrails', 'Track abandonment and misunderstandings about cancellation.'],
        ['Decision rule', 'Use baseline data to set the minimum useful gain, acceptable loss and guardrail limits before exposing anyone to B.']
      ]],
      ['h2', 'Verify the finding and test the change'],
      ['list', [
        'Obtain consent. Give people a neutral task on A. Ask observers to list problems independently before seeing the AI report, then match by step and cause.',
        'Record the actual change, version and rollout date. For an A/B test, randomly assign new users to A or B during the same period. Change one thing at a time to isolate its effect.',
        'Choose the sample size, duration, confidence interval method and stopping rules in advance. Show successful and assigned counts for each arm, along with dropouts and missing observations.'
      ]],
      ['p', 'Report the B rate minus the A rate in percentage points with a confidence interval. For an outcome such as error rate where a decrease is better, reverse the sign and interval endpoints when judging benefit.'],
      ['h2', 'Record user impact separately from AI results'],
      ['table', ['Status', 'Decision rule'], [
        ['untested', 'No independent user outcome test yet.'],
        ['harmful', 'A guardrail breach is confirmed or the entire reliable interval exceeds the acceptable loss.'],
        ['validated', 'The entire interval from a reviewed randomized test meets the minimum useful benefit and guardrails pass.'],
        ['no_meaningful_effect', 'The entire interval from a reviewed randomized test lies inside the negligible range and guardrails pass.'],
        ['inconclusive', 'Evidence is insufficient for a decision, for example a wide interval or pilot data alone.']
      ]],
      ['p', 'Show how many recommendations were tested out of all proposals. Divide validated recommendations by all tested recommendations, including inconclusive results. If none have been tested, display N/A for the success rate.'],
      ['note', 'Interpretation', 'Pilots and before/after comparisons can guide follow-up questions but cannot establish causality. A passing AI retest alone leaves user impact unknown.'],
      ['h2', 'Check what your installation supports'],
      ['p', 'Use a manual register with the published v0.7.2 release. The `impact` command is in development. If you work from a source checkout, check the command list from the repository root and use it only if listed.'],
      ['code', 'Terminal', 'python skills/persona-swarm/scripts/swarm.py --help'],
      ['link', 'Review the retest procedure', '#retest']
    ]
  }
};
