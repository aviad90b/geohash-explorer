import os
from fastapi import FastAPI, WebSocket, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import uvicorn

app = FastAPI()

# הגדרת תיקיית ה-HTML
templates = Jinja2Templates(directory="templates")

# שמירת כל חיבורי המשתמשים הפעילים לצורך עדכוני "זמן אמת"
connected_clients = set()


@app.get("/", response_class=HTMLResponse)
async def get_index(request: Request):
    """
    נקודת הקצה הראשית שמגישה את עמוד המפה שלנו.
    """
    return templates.TemplateResponse("index.html", {"request": request})


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    ערוץ ה-WebSocket הפתוח שדרכו אנחנו יכולים לדחוף נתונים למפה.
    """
    await websocket.accept()
    connected_clients.add(websocket)
    try:
        while True:
            # שומר את החיבור פתוח
            data = await websocket.receive_text()
    except Exception:
        pass
    finally:
        connected_clients.remove(websocket)


@app.get("/push/{geohash}")
async def push_geohash(geohash: str):
    """
    API קריאה חיצוני - קריאה לנתיב הזה "תדחוף" את הגיאוהאש לכל מי שכרגע צופה במפה!
    """
    dead_clients = set()
    for client in connected_clients:
        try:
            await client.send_json({"geohash": geohash})
        except:
            dead_clients.add(client)

    # ניקוי לקוחות שהתנתקו
    for dead in dead_clients:
        connected_clients.remove(dead)

    return {"status": "success", "geohash": geohash, "pushed_to": len(connected_clients)}


if __name__ == "__main__":
    # מקבל את הפורט מהענן, ואם אין - משתמש ב-8000
    port = int(os.environ.get("PORT", 8000))
    print(f"השרת פועל! מאזין לפורט {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)