from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import pandas as pd
import pywhatkit as kit
import time
import os

app = FastAPI()

# Templates & Static
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Create uploads folder safely
if not os.path.exists("uploads"):
    os.makedirs("uploads")


# Convert Google Sheet link to CSV
def convert_google_sheet_link(url):
    if "docs.google.com/spreadsheets" in url:
        sheet_id = url.split("/d/")[1].split("/")[0]
        return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
    return url


# Home Page
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


# Send Messages
@app.post("/send")
async def send_messages(
    file: UploadFile = File(None),
    sheet_link: str = Form(None)
):
    try:
        # Load Data
        if file and file.filename:
            file_path = f"uploads/{file.filename}"

            with open(file_path, "wb") as f:
                f.write(await file.read())

            if file.filename.endswith(".csv"):
                data = pd.read_csv(file_path)
            else:
                data = pd.read_excel(file_path)

        elif sheet_link and sheet_link.strip():
            sheet_link = convert_google_sheet_link(sheet_link)
            data = pd.read_csv(sheet_link)

        else:
            return {"error": "Upload file OR paste sheet link"}

        # Clean column names
        data.columns = data.columns.str.lower().str.strip()

        required_cols = {"name", "phone", "message"}
        if not required_cols.issubset(set(data.columns)):
            return {"error": "Columns must be: name, phone, message"}

        success = 0
        failed = 0

        for _, row in data.iterrows():
            try:
                name = str(row["name"]).strip()
                phone = str(row["phone"]).strip()
                message = str(row["message"]).strip()

                if not phone.startswith("+91"):
                    phone = "+91" + phone

                final_message = f"Hi {name},\n{message}"

                kit.sendwhatmsg_instantly(
                    phone,
                    final_message,
                    wait_time=10,
                    tab_close=True,
                    close_time=3
                )

                print("✅ Sent:", phone)
                success += 1

                time.sleep(12)

            except Exception as e:
                print("❌ Failed:", phone, e)
                failed += 1

        return {
            "status": "Completed",
            "success": success,
            "failed": failed
        }

    except Exception as e:
        return {"error": str(e)}