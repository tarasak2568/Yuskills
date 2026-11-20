---
name: web-motion
description: เพิ่มหรือปรับ motion animation บนเว็บไซต์ เมื่อผู้ใช้ขอให้ส่วนของหน้าเว็บเคลื่อนไหว เช่น scroll reveal, stagger, micro-interaction ของปุ่ม หรือ transition ตอนเปิดปิดเมนู รองรับเว็บ HTML และคอมโพเนนต์ในเฟรมเวิร์กเดิม
---

# Web Motion

เริ่มจากหน้าและองค์ประกอบที่ผู้ใช้ระบุ ลองใช้งานก่อนแก้เพื่อดูว่าอะไรเป็นตัวเปลี่ยนสถานะ เช่น การคลิก การเลื่อนเข้าจอ หรือการเปลี่ยนหน้า ตรวจ CSS และแพ็กเกจของโปรเจกต์เพื่อใช้ค่าเวลา easing และเครื่องมือที่มีอยู่ให้เข้ากับเว็บเดิม

## เลือกวิธีตามพฤติกรรม

| เมื่อผู้ใช้ต้องการ | วิธีลงมือ |
| --- | --- |
| ปุ่มตอบสนองตอนชี้หรือกด | ใช้ CSS transition กับสถานะที่เกี่ยวข้อง เช่น `:active` สำหรับจังหวะกด จำกัด hover ด้วย `@media (hover: hover)` และคงวงโฟกัสสำหรับคีย์บอร์ด |
| การ์ดปรากฏทีละใบเมื่อเลื่อนถึง | ใช้ observer ร่วมกันสำหรับกลุ่มการ์ด เริ่ม keyframes เมื่อแต่ละใบเข้าจอแล้ว `unobserve` หากต้องเล่นครั้งเดียว คิด delay ตามลำดับภายในกลุ่มและจำกัดเวลารอเพื่อให้รายการยาวยังอ่านได้ทันที |
| เปิดปิดเมนูหรือแผงรายละเอียด | ผูกภาพเคลื่อนไหวกับสถานะเปิดจริง ให้การคลิกซ้ำระหว่างทางกลับทิศได้ รักษา `aria-expanded` และจัดการโฟกัสให้สัมพันธ์กับสถานะ แม้แอนิเมชันถูกข้าม |
| เปลี่ยนฉากหรือเล่นหลายจังหวะต่อเนื่อง | ใช้ timeline ของไลบรารีที่โปรเจกต์มี หรือ Web Animations API เมื่อจำเป็นต้องควบคุมการเล่น ยกเลิกงานของฉากเดิมเมื่อคอมโพเนนต์ถูกถอดหรือมีการนำทางซ้ำ |

## ตัวอย่าง scroll reveal ที่ยังอ่านได้เมื่อปิด JavaScript

เพิ่ม `data-reveal` ให้ส่วนที่ต้องการใน HTML ปล่อยเนื้อหาให้มองเห็นได้ตามค่าเริ่มต้น แล้วใส่ CSS เฉพาะเอฟเฟกต์ที่ขอ ตัวอย่างนี้ขยับจากระยะสั้นและยังเห็นข้อความได้ตั้งแต่เฟรมแรก

```css
@media (prefers-reduced-motion: no-preference) {
  [data-reveal].is-revealing {
    animation: card-enter 320ms ease-out;
  }
  @keyframes card-enter {
    from { opacity: 0.65; transform: translateY(0.5rem); }
    to   { opacity: 1; transform: translateY(0); }
  }
}
```

เรียกโค้ดนี้หลัง DOM พร้อม เช่น จากสคริปต์ที่ใช้ `defer` ในเว็บที่ใช้คอมโพเนนต์ ให้สร้าง observer หลัง mount และเรียก `disconnect()` ตอน unmount ถ้าการ์ดมี transform สำหรับ hover อยู่แล้ว ให้แยกเอฟเฟกต์เข้าและ hover ไว้คนละองค์ประกอบ

```js
if ("IntersectionObserver" in window) {
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-revealing");
        observer.unobserve(entry.target);
      }
    }
  });
  document.querySelectorAll("[data-reveal]").forEach((card) => observer.observe(card));
}
```

## ตรวจหน้าเว็บหลังแก้

- ทดลอง trigger จริงบนเดสก์ท็อปและมือถือ สำหรับปุ่มและเมนูให้ลองแตะ ใช้คีย์บอร์ด และกดซ้ำก่อนจบ transition ตรวจว่าคำสั่งล่าสุดให้สถานะและโฟกัสที่ถูกต้อง
- เปิด `prefers-reduced-motion: reduce` แล้วลองเส้นทางเดิม ให้ผู้ใช้เห็นสถานะปลายทางทันที โดยเฉพาะเมื่อโค้ดเดิมรอ `transitionend` หรือ `animationend` เพื่อเปิดให้โต้ตอบ
- ถ้าการเลื่อนกระตุกหรือเลย์เอาต์ขยับ ให้ตรวจองค์ประกอบที่กำลัง animate เริ่มจาก `transform` และ `opacity` สำหรับการเลื่อนหรือละลายภาพ แล้วทดสอบกับเนื้อหาและจำนวนรายการจริง
