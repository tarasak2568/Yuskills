# Yuskills

ชุดสกิลภาษาไทยสำหรับ Gemini CLI, Claude Code และ OpenAI Codex (GPT) ครอบคลุมงานเว็บไซต์ กราฟิก Adobe โมเดล Blender และคลิปวิดีโอ เลือกติดตั้งโปรแกรมตามงานที่จะทำ เช่น ถ้าต้องการสร้างเว็บ HTML อย่างเดียว ใช้ผู้ช่วยที่เลือกกับเบราว์เซอร์ก็เริ่มได้

## แต่ละสกิลทำอะไรได้

| สกิล | สิ่งที่สั่งให้ทำได้ | เทคโนโลยี | โปรแกรมเพิ่มเติมสำหรับงานนั้น |
| --- | --- | --- | --- |
| [web-design](web-design/SKILL.md) | ออกแบบเว็บ 3 แนว เปิดพรีวิวเปรียบเทียบ แล้วสรุปสี ฟอนต์ และระยะห่างใน `DESIGN.md` | HTML, CSS, design tokens | เบราว์เซอร์สำหรับดูพรีวิว ใช้ Python 3 เฉพาะเมื่อเรียกสคริปต์ตรวจคอนทราสต์สี |
| [web-build](web-build/SKILL.md) | สร้างเว็บจากบรีฟหรือ `DESIGN.md` ให้รองรับมือถือ พร้อมฟอร์มและ SEO พื้นฐานตามโจทย์ | เทมเพลต HTML, CSS, JavaScript หรือชุดเทคโนโลยีของโปรเจกต์เดิม | เว็บจากเทมเพลตใช้เบราว์เซอร์ งาน PHP ใช้ PHP ส่วนงาน React หรือ Next.js ใช้ Node.js และแพ็กเกจตามโปรเจกต์ |
| [web-decorate](web-decorate/SKILL.md) | ปรับหน้าเว็บเดิม เช่น ตัวอักษร สี ปุ่ม ระยะห่าง และแอนิเมชัน พร้อมตรวจหน้ามือถือและเดสก์ท็อป | CSS และ HTML/JavaScript ของเว็บเดิม | เบราว์เซอร์ และเครื่องมือที่เว็บเดิมใช้เปิดหรือ build |
| [web-seo](web-seo/SKILL.md) | ตรวจ SEO รายหน้าจากไฟล์ โฟลเดอร์ หรือ URL หา title และ description ซ้ำ แก้ต้นฉบับเมื่อเข้าถึงได้ และเทียบผลก่อน–หลัง | Python, HTML, JSON-LD, robots.txt, sitemap XML | Python 3.8 ขึ้นไปสำหรับตัวตรวจอัตโนมัติ การตรวจ URL ออนไลน์ใช้อินเทอร์เน็ต |
| [adobe-graphic-design](adobe-graphic-design/SKILL.md) | ออกแบบโลโก้ โปสเตอร์ และแบนเนอร์ เปิดผลใน Illustrator หรือ Photoshop งาน AI ใช้พาธ ข้อความ และเลเยอร์ที่แก้ได้ งาน PSD แยกเลเยอร์และวางภาพเป็น Smart Object | Windows PowerShell, COM และ Adobe ExtendScript (JSX) | บน Windows ให้ติดตั้งและเปิดใช้งาน **Illustrator Desktop** สำหรับ AI หรือ **Photoshop Desktop** สำหรับ PSD ใช้ Python 3 เพิ่มเมื่อค้นหรือดาวน์โหลดภาพฟรี |
| [blender-model](blender-model/SKILL.md) | เปิด Blender สร้างโมเดลตามบรีฟ หรือค้นโมเดลฟรีแล้วปรับขนาด วัสดุ และชิ้นส่วน นำเข้า GLB/glTF และบันทึกเป็น `.blend` | Python, Blender Python API (`bpy`), glTF และ Poly Haven API | **Blender Desktop** และ **Python 3** สำหรับตัวเปิดโปรแกรมและตัวค้นโมเดล ส่วน `bpy` ใช้ตัวที่มากับ Blender |
| [ffmpeg-video](ffmpeg-video/SKILL.md) | ค้นฟุตเทจ รูป และเพลงฟรีตามบรีฟไทย เรนเดอร์เป็น MP4 พร้อมเครดิต หรือตัดต่อวิดีโอเดิม | FFmpeg, ffprobe, H.264, AAC และ libass | ติดตั้ง FFmpeg บนเครื่อง ให้เรียก `ffmpeg` และ `ffprobe` จาก PATH ได้ ใช้ Python 3 สำหรับตัวสร้างคลิปจากบรีฟ JSON และฟอนต์ไทยสำหรับคำบรรยาย |

## ติดตั้งบน Windows

ติดตั้งและลงชื่อเข้าใช้ผู้ช่วยที่ต้องการบนเครื่อง Windows แล้วดาวน์โหลดรีโพด้วย **Code → Download ZIP** และแตกไฟล์ หรือใช้ Git

```powershell
git clone https://github.com/tarasak2568/Yuskills.git
cd Yuskills
```

เปิด PowerShell ในโฟลเดอร์ที่มี README นี้ แล้วติดตั้งทั้ง 7 สกิลให้ผู้ช่วยทั้งสามด้วยคำสั่งเดียว

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install-skills.ps1 -Agent all
```

หากใช้เพียงค่ายเดียว ให้เปลี่ยน `all` เป็นค่าจากตาราง คำสั่งนี้คัดลอก `SKILL.md` พร้อมสคริปต์ เทมเพลต และไฟล์อ้างอิง โปรแกรมสำหรับทำงานจริง เช่น Blender, Illustrator และ FFmpeg ให้ติดตั้งตามตารางสกิลด้านบน

| ผู้ช่วยบนเครื่อง | ค่า `-Agent` | ที่ติดตั้งและวิธีตรวจ |
| --- | --- | --- |
| Gemini CLI | `gemini` | ใช้ `%USERPROFILE%\.agents\skills` ตรวจด้วย `gemini skills list` หรือ `/skills reload` ในเซสชันที่เปิดอยู่ [คู่มือ Gemini CLI](https://geminicli.com/docs/cli/skills/) |
| Claude Code | `claude` | ใช้ `%USERPROFILE%\.claude\skills` หรือ `skills` ใต้ `CLAUDE_CONFIG_DIR` เมื่อกำหนดไว้ เปิด Claude Code ในโฟลเดอร์งานแล้วพิมพ์ `/ffmpeg-video` ตามด้วยบรีฟ [คู่มือ Claude Code](https://code.claude.com/docs/en/skills) |
| OpenAI Codex (GPT) | `codex` หรือ `gpt` | ใช้ `%USERPROFILE%\.agents\skills` ร่วมกับ Gemini เปิดเซสชันใหม่แล้วพิมพ์ `$ffmpeg-video` ตามด้วยบรีฟ [คู่มือสกิล OpenAI](https://developers.openai.com/codex/skills/) |

**ตัวอย่างเดียวกันสำหรับทั้งสามค่าย** เปิดผู้ช่วยในโฟลเดอร์งานแล้วพิมพ์ “ใช้ ffmpeg-video สร้างคลิปแนวตั้ง 6 วินาที มีข้อความว่า สวัสดีตอนเช้า แล้วส่งเป็น MP4” การเปิดแอปบนเดสก์ท็อปและการอ่านไฟล์ใช้สิทธิ์ของเซสชันที่รันบนเครื่องนั้น

สำหรับผู้ที่ติดตั้ง Yuskills ใน `%USERPROFILE%\.codex\skills` ไว้แล้ว โหมด `codex`, `gpt` และ `all` จะอัปเดตตำแหน่งเดิมด้วย และเคารพค่า `CODEX_HOME` ตัวติดตั้งเดิม `install-codex-skills.cmd` ยังใช้กับปลายทางเดิมหรือพาธที่ระบุเองได้ การอัปเดตครั้งถัดไปให้ใช้ `git pull` หรือดาวน์โหลด ZIP ใหม่แล้วรันตัวติดตั้งซ้ำ

### เตรียม FFmpeg สำหรับสร้างคลิป

รัน `ffmpeg -version` และ `ffprobe -version` ใน PowerShell ถ้าพบทั้งคู่ ใช้ชุดที่ติดตั้งอยู่ได้เลย หากยังขาด ให้ดาวน์โหลด Windows build ที่มีทั้งสองไฟล์ แตก ZIP แล้วเพิ่มโฟลเดอร์ `bin` เข้า PATH ของผู้ใช้ เปิด PowerShell ใหม่เพื่อตรวจซ้ำ เลือกรุ่นที่มี libx264 และ libass สำหรับคลิป H.264 พร้อมข้อความไทย [หน้าดาวน์โหลด FFmpeg](https://ffmpeg.org/download.html)

## บริการเสริมและการเชื่อมต่อ

- **สื่อฟรีสำหรับคลิป** ค้นวิดีโอ รูป และเสียงจาก Wikimedia Commons ค้นรูปและเพลงเพิ่มผ่าน Openverse และค้นวิดีโอหรือภาพถ่ายจาก Pexels เมื่อมี `PEXELS_API_KEY` นำเข้าลิงก์ดาวน์โหลดที่เจ้าของอนุญาตจากแหล่งอื่นได้พร้อมเครดิตรายชิ้น
- **ภาพฟรีสำหรับ Adobe** ใช้อินเทอร์เน็ตค้นผ่าน Openverse, Wikimedia Commons และ Art Institute of Chicago หรือนำเข้าจากหมายเลขชิ้นงานของ The Met พร้อมเก็บเครดิตและสิทธิ์รายภาพ ถ้าต้องการค้น Pexels ผ่าน API ให้ตั้งตัวแปรสภาพแวดล้อม `PEXELS_API_KEY` บนเครื่อง
- **โมเดลฟรีสำหรับ Blender** ใช้อินเทอร์เน็ตค้นและดาวน์โหลดโมเดล CC0 จาก Poly Haven พร้อมพื้นผิวและเครดิต การสร้างจากบรีฟด้วยวัตถุและวัสดุในเครื่องทำได้ออฟไลน์ในส่วนของ Blender
- **การเปิดโปรแกรม Adobe** ตัวเรียกใช้แอปเดสก์ท็อปที่ลงทะเบียน COM ใน Windows ส่วน Blender ใช้ไฟล์โปรแกรมโดยตรง หากติดตั้ง Blender ไว้นอกตำแหน่งมาตรฐาน ตัวเปิดรองรับ `--blender` เพื่อระบุพาธ

## ตัวอย่างคำสั่งภาษาไทย

- **web-design** — “ออกแบบเว็บร้านกาแฟ 3 แนว ให้เปิดเทียบกันได้ แล้วทำ DESIGN.md ของแนวที่เลือก”
- **web-build** — “สร้างหน้าเว็บร้านกาแฟตาม DESIGN.md ให้เมนูอ่านง่ายบนมือถือ”
- **web-decorate** — “ปรับหน้าเมนูเดิมให้ราคาอ่านง่าย และปุ่มสั่งซื้อกดสะดวกบนมือถือ”
- **web-seo** — “ตรวจ SEO ทุกหน้าในโฟลเดอร์นี้ แก้ชื่อหน้าที่ซ้ำ แล้วสรุปก่อนและหลังแยกตามหน้า”
- **adobe-graphic-design** — “วาดโลโก้บ้านดอยใน Illustrator เป็นเวกเตอร์ล้วน แยกสัญลักษณ์กับตัวอักษรคนละเลเยอร์”
- **blender-model** — “หาโมเดลเก้าอี้ไม้ฟรี เพิ่มเบาะสีเขียว ปรับความสูงรวมเป็น 45 ซม. แล้วเปิดใน Blender”
- **ffmpeg-video** — “สร้างคลิปทะเลแนวตั้ง 15 วินาที หาคลิปคลื่น รูปชายหาด และเพลงเปียโนฟรี ใส่คำบรรยายไทย แล้วส่ง MP4 พร้อมเครดิต”

ทดสอบการสร้างและเปิดไฟล์จริงบน Windows ด้วย **Illustrator 2025** และ **Blender 5.3.0** แล้ว ฝั่ง Photoshop มีสคริปต์สร้าง PSD พร้อมตัวอย่าง JSX แต่ยังรอการทดสอบกับ Photoshop Desktop
