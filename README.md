<div align="center">
  <img src="assets/logo.png" width="140" alt="OMP Provider Manager Logo" />
  <h1>OMP Provider Manager</h1>
  <p><b>A Modern, Sleek CustomTkinter Desktop App for Managing AI Providers & Models in Oh My Pi (OMP)</b></p>
</div>

---

เครื่องมือ Windows แบบ CustomTkinter Dark UI สำหรับจัดการ custom provider ของ Oh My Pi (OMP) ผ่านไฟล์:

~~~text
%USERPROFILE%\.omp\agent\models.yml
~~~

โปรแกรมช่วยสร้างและแก้ไข provider/model, เรียก GET /v1/models, ตรวจ connection, preview/validate YAML, สำรองไฟล์ก่อนบันทึก และเก็บ API key ใน Windows user environment แทนการเขียน key จริงลง YAML

## สิ่งที่ต้องมี

- Windows 10/11
- Python 3.10 ขึ้นไป พร้อม tkinter และ customtkinter
- OMP ติดตั้งแล้ว หากต้องการใช้ปุ่ม Validate OMP CLI

## ติดตั้งและเปิดโปรแกรม

เปิด PowerShell ในโฟลเดอร์โปรเจกต์:

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
~~~

หาก PowerShell ไม่อนุญาตให้ activate environment ให้รันโปรแกรมด้วย Python ใน environment โดยตรง หรือเปิด Command Prompt แล้วใช้:

~~~bat
.venv\Scripts\activate.bat
python main.py
~~~

เมื่อเปิดครั้งแรก หากไม่มีไฟล์ models.yml โปรแกรมจะแสดง configuration ว่างและจะสร้างโฟลเดอร์ให้อัตโนมัติเมื่อกด Save

## การเพิ่ม provider

1. กด Add Provider
2. ใส่ Provider ID เช่น merge-gateway
3. ใส่ Base URL ของ API root เช่น https://gateway.example.com/v1
4. เลือก API protocol ที่ตรงกับ backend
5. เลือก auth เป็น apiKey หรือ none
6. ถ้าใช้ apiKey ให้ใส่ชื่อ environment variable เช่น MERGE_GATEWAY_API_KEY
7. ใส่ key ในช่อง API key value แล้วกด Store in Windows user environment
8. กด Test Connection หรือ Fetch Models
9. ตรวจ model metadata แล้วกด Save Provider

Provider ID คือชื่อ canonical ที่ OMP ใช้ระบุ provider โปรแกรมจึงใช้ ID นี้เป็นชื่อในรายการด้วย ส่วน model สามารถมี ID และชื่อแสดงผลแยกกัน

## API protocol ที่รองรับใน V1

- openai-completions
- openai-responses
- openai-codex-responses
- anthropic-messages
- google-generative-ai

Fetch Models จะเรียก Base URL + /models ดังนั้น Base URL ที่ลงท้ายด้วย /v1 จะเรียก /v1/models โดยอัตโนมัติ โปรแกรมรองรับผลลัพธ์ทั้งรูปแบบ { data: [...] } และ list โดยตรง

ผู้ให้บริการบาง protocol อาจไม่มี endpoint /v1/models ในกรณีนั้นให้เพิ่ม model ด้วย Add Model โดยกรอก ID, ชื่อ, context window และ max tokens ด้วยตนเอง

## API key และความปลอดภัย

- ช่อง API key value ใช้ชั่วคราวสำหรับบันทึกหรือทดสอบเท่านั้น
- เมื่อกด Store key จะถูกเขียนไปยัง HKCU\Environment ของ Windows user ปัจจุบัน
- models.yml จะบันทึกเพียงชื่อ environment variable เช่น apiKey: MERGE_GATEWAY_API_KEY
- YAML preview, status message และ error message จะไม่แสดง key จริง
- อย่าใส่ key จริงลง examples/models.yml, README หรือไฟล์ที่จะแชร์
- การเปลี่ยน environment variable อาจมีผลกับโปรแกรมที่เปิดใหม่หลังจากการบันทึก

## YAML และ backup

โปรแกรมใช้ safe YAML parser, ปฏิเสธ duplicate mapping keys และตรวจ provider/model ID, URL, protocol, auth และตัวเลข metadata ก่อนบันทึก

ทุกครั้งที่มี models.yml เดิม โปรแกรมจะสร้างไฟล์ backup ในโฟลเดอร์เดียวกัน เช่น:

~~~text
models.yml.backup-20260826-143005
~~~

การบันทึกจะเขียนไฟล์ชั่วคราวและแทนที่แบบ atomic หากเขียนไม่สำเร็จ ไฟล์เดิมจะยังคงอยู่

## Validate OMP CLI

ปุ่ม Validate OMP CLI ค้นหา omp ใน PATH และรัน:

~~~powershell
omp --version
~~~

การตรวจ YAML ในโปรแกรมเป็น local validation จึงยังใช้งานได้แม้เครื่องยังไม่ได้ติดตั้ง OMP

## ทดสอบ

ติดตั้ง development dependencies แล้วรัน:

~~~powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
~~~

tests ใช้ fake HTTP transport, fake process runner และ in-memory environment backend จึงไม่เรียก API จริง ไม่ใช้ API key จริง และไม่แก้ registry จริง

## Build เป็น EXE

รันจาก PowerShell:

~~~powershell
.\build.ps1 -Clean
~~~

หรือ double-click/รัน:

~~~bat
build.bat -Clean
~~~

ไฟล์จะอยู่ที่:

~~~text
dist\OMPProviderManager.exe
~~~

Build script ใช้ PyInstaller แบบ one-file/windowed และไม่คัดลอกโฟลเดอร์ .omp หรือ configuration ของผู้ใช้เข้าไปใน EXE

## Troubleshooting

### ไม่พบ PyYAML หรือ pytest

ตรวจว่า activate .venv แล้ว และรันคำสั่งติดตั้ง requirements ใหม่

### ไม่พบ OMP CLI

ติดตั้ง OMP แล้วตรวจว่าโฟลเดอร์ executable อยู่ใน PATH จากนั้นเปิด terminal ใหม่และกด Validate OMP CLI อีกครั้ง

### Test/Fetch ได้ 401 หรือ 403

ตรวจชื่อ environment variable, กด Store key ใหม่ และตรวจว่า provider ต้องการ Bearer Authorization หรือไม่

### environment variable ยังว่าง

โปรแกรมจะเตือนเฉพาะกรณี variable name ไม่เป็นรูปแบบมาตรฐาน การมีชื่อใน YAML ไม่ได้แปลว่ามีค่าจริงใน Windows user environment

### ได้ invalid JSON หรือ model list ไม่ถูกต้อง

ตรวจว่า Base URL ถูกต้องและ endpoint GET /v1/models ส่ง JSON รูปแบบ data list หรือ top-level list

### ต้องการใช้ provider ที่ไม่มี /v1/models

ใช้ Add Model เพื่อกรอก model ID และ metadata เอง แล้วบันทึก provider
