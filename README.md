# LeadFlow

A sales CRM that helps teams reply to enquiries on time. Every enquiry becomes a lead with an owner,
a status and a waiting clock. AI reads the message and drafts a reply, and a person approves it.

**Live demo:** https://leadflow-xd9q.onrender.com (press **Try the demo**, no sign-up needed)

The free server sleeps when nobody uses it, so the first visit can be slow.

![The Today page lists who to contact first](docs/today.png)

## The problem

Enquiries arrive by website, email and phone. Nobody knows who should answer, follow-ups are
forgotten and the customer buys from someone else.

## What it does

- A public enquiry form for each company
- A Today page: urgent leads first, then the longest wait
- Notes, status history, owners, follow-up dates and reminders
- Manager and salesperson roles
- A private one-click demo

### AI features

| Feature        | How it works                                                                       |
| -------------- | ---------------------------------------------------------------------------------- |
| Lead reader    | Gemini returns fixed fields (need, budget, people, urgency), checked with Pydantic |
| Reply writer   | Finds the company's own facts with pgvector, then drafts a reply from them (RAG)   |
| Ask LeadFlow   | An agent that answers questions by calling two read-only functions                 |
| Quality report | 30 sample enquiries with known answers measure accuracy, speed and cost            |

If Gemini is off or fails, keyword rules and a template take over, so no lead is lost.

## AI quality

| Reader                   | All fields                                                  | Urgency | Budget | People | Need |
| ------------------------ | ----------------------------------------------------------- | ------- | ------ | ------ | ---- |
| Keyword rules (baseline) | 78%                                                         | 77%     | 77%    | 80%    | 77%  |
| Gemini                   | Run `python manage.py check_ai_quality` and add your result |         |        |        |      |

The 30 samples are written by hand and are a small test, not proof of accuracy on real customers.

## How it is built

```
React + TypeScript  ->  Django REST API  ->  PostgreSQL + pgvector
                              |
                     background job  ->  Google Gemini
```

| Folder      | What is inside                                         |
| ----------- | ------------------------------------------------------ |
| `accounts/` | Companies, users, login, demo                          |
| `leads/`    | Leads, replies, reminders, dashboard                   |
| `ai/`       | The four AI features. Only `gemini.py` talks to Google |
| `frontend/` | React screens                                          |
| `tests/`    | Automated tests                                        |

## Security

- Every query starts from the logged-in user's company, and tests try to break this
- The refresh token is in a cookie that JavaScript can't read. The access token lasts 15 minutes
- Customer messages are marked as data for the AI, and the AI can't send or change anything
- The assistant never receives customers' email addresses or phone numbers from their contact fields
- Logins, sign-ups, enquiries and AI calls are limited

## Run it with Docker

```bash
docker compose up --build
```

Open http://localhost:8000. This also starts Celery and Redis.

## Run it without Docker

You need Python 3.13, Node 22 and a PostgreSQL database with pgvector, such as a free one from
[Neon](https://neon.com).

```bash
python -m venv venv
venv\Scripts\activate            # Mac or Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # Mac or Linux: cp. Then fill in SECRET_KEY and DATABASE_URL
python manage.py migrate
python manage.py runserver
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

| Command                             | What it does                                                      |
| ----------------------------------- | ----------------------------------------------------------------- |
| `pytest`                            | Runs the tests. They never call Gemini                            |
| `python manage.py createsuperuser`  | Makes a login for `/admin/`                                       |
| `python manage.py check_ai_quality` | Tests Gemini on 30 samples. Add `--reader rules` for the baseline |
| `python manage.py embed_facts`      | Prepares facts that were saved while Gemini was off               |
| `python manage.py send_reminders`   | Sends reminders now                                               |

To put it online, see [DEPLOY.md](DEPLOY.md).

## Known limits

- No password reset by email yet
- Without Redis, a background job is lost if the server restarts while it runs. The lead itself is safe
- Use only made-up customer data on Gemini's free tier, because Google may use it to improve its products
