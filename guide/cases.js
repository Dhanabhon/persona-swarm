const useCases = [
  {
    id: 'pricing',
    title: ['ตรวจว่าราคาแพ็กเกจเข้าใจง่ายไหม', 'Check how readers interpret pricing'],
    audience: ['ทีมกำหนดราคา', 'Pricing teams'],
    question: ['ทีม 8 คนจะถูกเรียกเก็บเงินครั้งแรกเมื่อไรและเท่าไร หากเลือกจ่ายรายปี?', 'For a team of eight on annual billing, when is the first charge and how much is it?'],
    evidence: ['ตารางราคาต่อคน จำนวนขั้นต่ำ ระยะทดลอง และเงื่อนไขเรียกเก็บเงิน', 'Per-seat pricing, minimum seats, trial length and billing terms.'],
    command: '$persona-swarm pricing --business --evidence .persona-swarm/evidence/A.md --preview',
    outcome: ['ดูว่าผู้ประเมินตีความราคาต่อเดือนกับยอดชำระรายปีต่างกันตรงไหน', 'Find where reviewers confuse the monthly rate with the annual charge.'],
    verify: ['คำนวณยอดจากเงื่อนไขจริง แล้ววัดสัดส่วนผู้ใช้ที่ตอบถูกทั้งยอดและวันเรียกเก็บ', 'Calculate the total from the terms. Measure how many people get both the amount and date right.'],
  },
  {
    id: 'onboarding',
    title: ['หาจุดติดขัดของผู้ใช้ใหม่', 'Help new users find the first step'],
    audience: ['นักออกแบบ UX', 'UX designers'],
    question: ['หลังสมัคร ผู้ใช้ใหม่จะรู้ได้อย่างไรว่าต้องกดตรงไหนเพื่อสร้างงานชิ้นแรก?', 'After signing up, how would someone find the action to create their first task?'],
    evidence: ['หน้าต้อนรับ หน้ารายการว่าง และข้อความบนปุ่มสร้างงาน', 'The welcome screen, empty task list and button labels.'],
    command: '$persona-swarm ux --scenario onboarding --evidence .persona-swarm/evidence/A.md --preview',
    outcome: ['หาปุ่มหรือคำแนะนำที่ทำให้ผู้ประเมินเลือกขั้นตอนถัดไปต่างกัน', 'See which labels or instructions lead reviewers toward different next steps.'],
    verify: ['ให้ผู้ใช้ใหม่ลองในต้นแบบ นับจำนวนคนที่สร้างงานสำเร็จโดยไม่ต้องบอกวิธี', 'Give new users a prototype. Count how many create a task without hints.'],
  },
  {
    id: 'brand',
    title: ['ตรวจคำสัญญาบนหน้าเว็บ', 'Check a landing page promise'],
    audience: ['ทีมการตลาด', 'Marketing teams'],
    question: ['ข้อความ “เริ่มได้ฟรี” สอดคล้องกับเงื่อนไขที่เห็นตอนสมัครหรือไม่?', 'Does the “Start for free” headline match the terms shown at signup?'],
    evidence: ['ใส่ข้อความหน้าเว็บและหน้าสมัครใน `A.md` เก็บคำสัญญาที่ทีมอนุมัติไว้ใน `.persona-swarm/brand.md`', 'Put the landing page and signup copy in `A.md`. Keep the approved promise in `.persona-swarm/brand.md`.'],
    command: '$persona-swarm brand --evidence .persona-swarm/evidence/A.md --preview',
    outcome: ['ดูว่าข้อความจุดใดทำให้คาดว่าจะใช้ฟรีต่อเนื่อง ทั้งที่มีวันสิ้นสุดการทดลอง', 'Identify copy that suggests an ongoing free plan when the trial actually expires.'],
    verify: ['ให้คนอ่านหน้าเว็บแล้วอธิบายสิ่งที่จะเกิดขึ้นเมื่อหมดช่วงทดลอง เทียบคำตอบกับเงื่อนไขจริง', 'Ask readers what happens when the trial ends. Compare their answers with the actual terms.'],
  },
  {
    id: 'concept',
    title: ['ทดสอบไอเดียก่อนพัฒนา', 'Test a concept before building'],
    audience: ['ผู้จัดการผลิตภัณฑ์', 'Product managers'],
    question: ['เจ้าของร้านเข้าใจไหมว่าระบบแจ้งเตือนสต็อกช่วยตัดสินใจสั่งของเมื่อไร?', 'Can shop owners tell when a stock alert would help them reorder supplies?'],
    evidence: ['คำอธิบายแนวคิดสั้น ๆ และตัวอย่างแจ้งเตือนที่เจ้าของร้านจะเห็น', 'A short concept description and a sample alert a shop owner would see.'],
    command: '$persona-swarm quick --scenario concept-validation --evidence .persona-swarm/evidence/A.md --preview',
    outcome: ['ดูว่าผู้ประเมินเข้าใจว่าเป็นการแจ้งเตือน หรือคิดว่าระบบสั่งของให้อัตโนมัติ', 'See whether reviewers expect a reminder or an automatic order.'],
    verify: ['ให้เจ้าของร้านอธิบายว่าเกิดอะไรขึ้นแล้ว และยังต้องทำอะไรเองหลังได้รับแจ้งเตือน', 'Ask shop owners what has happened already and what they still need to do after the alert.'],
  },
  {
    id: 'checkout',
    title: ['ตรวจยอดรวมก่อนสั่งซื้อ', 'Check the total before checkout'],
    audience: ['ทีมร้านค้าออนไลน์', 'E-commerce teams'],
    question: ['ลูกค้าจะเห็นค่าจัดส่งและยอดสุทธิครั้งแรกที่ขั้นตอนไหน?', 'At which step can shoppers first see shipping costs and the final total?'],
    evidence: ['หน้าสินค้า ตะกร้า ตัวเลือกจัดส่ง และหน้าสรุปก่อนยืนยันคำสั่งซื้อ', 'Product page, cart, shipping options and order summary before confirmation.'],
    command: '$persona-swarm quick --scenario conversion --evidence .persona-swarm/evidence/A.md --preview',
    outcome: ['ระบุขั้นตอนที่ค่าใช้จ่ายแต่ละรายการปรากฏ และข้อมูลที่ยังขาดก่อนตัดสินใจ', 'Locate the first appearance of each fee and any missing information before commitment.'],
    verify: ['ให้ผู้ใช้ลองในต้นแบบจนถึงหน้าสรุป วัดสัดส่วนที่บอกยอดสุทธิถูกต้อง แล้วหยุดก่อนสั่งซื้อ', 'Use a prototype. Measure how many shoppers state the correct total and stop before placing an order.'],
  },
  {
    id: 'retest',
    title: ['ทดสอบซ้ำหลังแก้ข้อความ', 'Retest revised copy'],
    audience: ['ทีมผลิตภัณฑ์', 'Product teams'],
    question: ['เมื่อเปลี่ยนชื่อปุ่มแล้ว ผู้ประเมินชุดเดิมยังสับสนว่าจะเริ่มงานตรงไหนหรือไม่?', 'After a button rename, do the same personas still disagree about where to start?'],
    evidence: ['บันทึกข้อความหน้าจอที่แก้แล้วใน `.persona-swarm/evidence/B.md` ให้ผู้ประเมินเริ่มใหม่โดยไม่เห็นคำตอบเดิม', 'Save revised screen text in `.persona-swarm/evidence/B.md`. Give each reviewer a fresh context without their earlier answers.'],
    command: '$persona-swarm retest --baseline ID --product-version B --evidence .persona-swarm/evidence/B.md --preview',
    outcome: ['เทียบเหตุผลของแต่ละ Persona ในโจทย์เดิม ดูทั้งจุดที่เข้าใจดีขึ้นและปัญหาใหม่', 'Compare each persona’s reasoning on the same task. Check for clearer choices and new confusion.'],
    verify: ['สุ่มให้ผู้ใช้ใหม่แต่ละคนเห็น A หรือ B เพียงรุ่นเดียว แล้วเทียบอัตราการกดถูกครั้งแรก', 'Randomly show each new user either A or B. Compare the share of correct first clicks.'],
  },
];

function caseGuide(lang) {
  const t = (th, en) => lang === "th" ? th : en;
  return [
    ["lead", t(
      "เลือกงานที่ใกล้กับสิ่งที่คุณทำอยู่ ถ้าคุณมีหน้าจอ ข้อความ หรือแนวคิดให้ลองอ่าน Persona Swarm ช่วยหาจุดที่คนต่างบทบาทอาจเข้าใจต่างกันได้",
      "Choose a task like yours. If you have screens, copy or even a short concept, Persona Swarm can flag where different readers might interpret it differently."
    )],
    ["picker"],
    ["note", t("ตัวอย่างจากเดโม Pocket Pages", "Example from the Pocket Pages demo"), t(
      "หลังระบุวันต่ออายุและวิธียกเลิก คะแนนด้านราคาจาก AI ขยับจาก 5 เป็น 10 แต่คำตัดสินยังเป็น `INCONCLUSIVE` เพราะยังไม่มีหลักฐานว่ากู้บันทึกได้เมื่อโทรศัพท์หาย ขั้นต่อไปคือลองกู้คืนจริง",
      "After the screens explained renewal and cancellation, the AI pricing score rose from 5 to 10. The verdict stayed `INCONCLUSIVE` because the screens could not establish whether journals were recoverable after losing a phone. Recovery still needs a hands-on test."
    )],
    ["link", t("ดูรายงานตัวอย่างก่อนติดตั้ง", "See the example report before installing"), "#reports/3"],
    ["link", t("ลองเดโมในโฟลเดอร์แยก", "Try the demo in a separate folder"), "#demo"],
    ["p", t(
      "ตัวอย่างด้านล่างเป็นโจทย์สมมติ ใช้เลือกสิ่งที่จะทดสอบต่อ หากต้องการยืนยันยอดขาย อัตราสมัคร หรือพฤติกรรมจริง ให้เก็บข้อมูลจากผู้ใช้โดยตรง",
      "The examples below are hypothetical. Use them to decide what to test next. Sales, conversion and actual behavior require data from real people."
    )],
    ...useCases.flatMap(item => [
      ["h2", t(...item.title)],
      ["facts", [
        [t("เหมาะกับ", "Who it helps"), t(...item.audience)],
        [t("โจทย์", "Question"), t(...item.question)],
        [t("หลักฐานที่ต้องเตรียม", "What to prepare"), t(...item.evidence)],
        [t("สิ่งที่ดูจากรายงาน", "What to look for"), t(...item.outcome)],
        [t("วิธีวัดกับผู้ใช้จริง", "How to verify"), t(...item.verify)]
      ]],
      ["p", item.id === "retest" ?
        t("เก็บผลรอบ A ไว้ แทน `ID` ด้วยรหัสรอบนั้น แล้วดูแผนเปรียบเทียบก่อนเริ่ม",
          "Keep your A results. Substitute the baseline run ID for `ID` and preview the comparison.") :
        t("หลังตั้งค่าโปรเจกต์ ให้ใส่หลักฐานที่ลบข้อมูลส่วนตัวแล้วใน `.persona-swarm/evidence/A.md` แล้วดูแผนด้วย `--preview` ก่อนเรียกผู้ประเมิน",
          "Once your project is set up, save de-identified evidence in `.persona-swarm/evidence/A.md`. Use `--preview` to inspect the plan before starting reviewers.")],
      ["code", "Codex", item.command],
      ["link", t("ติดตั้งแบบ Global", "Install globally"), "#install"],
      item.id === "retest" ? ["link", t("วิธีทดสอบซ้ำ", "How to retest"), "#retest"] :
        ["link", t("ใช้กับโปรเจกต์ของคุณ", "Set up your project"), "#project"],
      ["link", t("กลับไปเลือกกรณีอื่น", "Browse other use cases"), "#cases"]
    ])
  ];
}
