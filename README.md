# FitFirst — HackTheFashion Global'26

Track: **Try-On Commerce**. A try-before-you-buy fitting room: occasion filter,
garment catalog, fit / size / return-risk guidance, Clothsy AI virtual try-on,
and a lookbook to compare looks before checkout. Built to cut size/fit returns.

## Run

```bash
python3 app.py            # mock mode, http://localhost:8765
CLOTHSY_API_KEY=<your key> python3 app.py   # live mode
```

No dependencies (Python 3 stdlib only).

## How the Clothsy AI try-on API is used

- Base `https://api.clothsyai.fabricvton.com/api/v1`, `Authorization: Bearer <key>` server-side only.
- `POST /tryons` with `personImageUrl`, `garmentImageUrl`, `title`, `consent:true`,
  and a UUID `Idempotency-Key`; then poll `GET /tryons/{id}` every 2.5s until
  `success`/`failed`; display `resultUrl` (valid 24h). 1 credit per finished try-on.
- Adult + photo-owner consent are enforced in UI and server (422 otherwise).
- Without a key the app runs in clearly labelled MOCK mode and never fabricates
  a Clothsy render. Results are labelled AI-generated on screen.

## Live verification status (2026-12-20)

- Sample inputs are AI-generated (fictional adult person + plain garment,
  no brands) in `evidence/person-generated.jpg` and `evidence/garment-generated.jpg`,
  so no real person's photo or consent is involved.
- A live try-on succeeded on 2026-12-20 via GitHub Actions
  (run 50573659548, "Live try-on check"): try-on id
  `55f2876c-1a55-4f4c-94f5-8d904ff6f0d4`, status `success`, 1 credit consumed.
  The real Clothsy result is saved as `evidence/live-result-1.jpg`
  (832x1248) and shown in the demo video. The API key was supplied only
  through a GitHub Actions secret and never appears in this repository.
- Mock-mode checks pass: `/api/health`, index 200, consent gate 422,
  mock try-on 200 with explicit MOCK labelling.

## Demo

- Video: see GitHub Releases (animated, English narration, burned-in subtitles).
- Sample person/garment images are AI-generated. No real customer photos are used.

License: MIT.
