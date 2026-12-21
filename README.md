# DocuMind: AI Document Intelligence Assistant

I built DocuMind so you can ask a PDF questions instead of scrolling through it. Upload a file, type what you want to know, and Gemini answers using the relevant parts of your document.

Try it here: https://ai-document-assistant-one-zeta.vercel.app/

## Screenshots
_Shown with sample data._

![Chat with a PDF](screenshots/chat.png)

| Home | Light mode |
|---|---|
| ![Home](screenshots/home.png) | ![Light mode](screenshots/theme.png) |

## What you can do

- Ask questions about one PDF or several in the same chat (add up to 5 at a time, 10 MB each)
- Come back to old chats, search them, or delete them
- Preview the PDFs you uploaded and remove the ones you don't need
- Save a conversation as a TXT or PDF file
- Switch between dark and light mode

## Tech Stack
| Layer | Technology |
|---|---|
| Frontend | React 19, Vite, jsPDF, React Markdown |
| Backend | FastAPI, Uvicorn, pypdf |
| AI | Google Gemini, `gemini-embedding-001` embeddings |
| Storage | ChromaDB (vectors), SQLite (chat history) |

## How it works

The backend pulls the text out of your PDF page by page and cuts it into small overlapping pieces. Each piece is turned into an embedding and stored in ChromaDB. When you ask something, it finds the closest matching pieces and sends them to Gemini along with your question.

## Run it on your machine
**Prerequisites:** Python 3.12+, Node.js 22.12+, and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/vaibhavmishram3/AI-Document-Intelligence-Assistant.git
cd AI-Document-Intelligence-Assistant
```

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
uvicorn main:app --reload
```
Set `GEMINI_API_KEY` in `backend/.env`. API docs: http://localhost:8000/docs

### Frontend
In a new terminal, from the project root:
```bash
cd frontend
npm install
echo "VITE_API_URL=http://localhost:8000" > .env
npm run dev
```
Open http://localhost:5173

## Main API Endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/sessions` | Upload a PDF and start a chat |
| GET | `/api/sessions` | List chats |
| POST | `/api/sessions/{id}/documents` | Add PDFs to a chat |
| GET / POST | `/api/sessions/{id}/messages` | Read messages / ask a question |
| DELETE | `/api/sessions/{id}` | Delete a chat |
| POST | `/api/summarize` | Summarize a PDF |

## One thing to know

There's no login yet, so everyone using the live demo sees the same chats and documents. Please don't upload anything private.

## Author
**Vaibhav Mishra** — [@vaibhavmishram3](https://github.com/vaibhavmishram3)
