# Activity and style recognition demo

See [PLAN.md](PLAN.md) for the plan and progress.

The code is in three other repositories, linked here as submodules:

| Folder | Repository | Role |
|---|---|---|
| `frontend/` | [mindspeakai-cv-frontend](https://github.com/mindspeakai-org/mindspeakai-cv-frontend) | Dashboard |
| `backend/` | [mindspeakai-cv-backend](https://github.com/mindspeakai-org/mindspeakai-cv-backend) | API and storage |
| `pipeline/` | [mindspeakai-cv-pipeline](https://github.com/mindspeakai-org/mindspeakai-cv-pipeline) | Computer vision |

This one holds the plan, the scripts that start them and the server setup. To get everything:

```sh
git clone --recurse-submodules git@github.com:mindspeakai-org/mindspeakai-cv-demo.git
```

Each link points at one exact commit. After pushing a change in one of the three, move the link here:

```sh
git add backend && git commit -m "Update backend" && git push
```

A fresh clone has no branch checked out in those folders: run `git switch main` in one before
changing it. To fetch the linked versions later, use `git pull --recurse-submodules`.

Needs `uv`, `pnpm`, Node and `ffmpeg`.

```sh
./dev.sh        # then open http://localhost:3000
```

## On a phone

```sh
./phone.sh      # stop dev.sh first, they share the same data
```

1. Join the same Wi-Fi as this computer and scan the code in the terminal with the phone's camera.
2. The browser warns about the certificate, because this computer made it. Choose to continue.
3. Tap Pair, then allow the camera when asked.
4. To keep it as an app, use "Add to Home Screen" in the browser's menu.

Only use it on a network you trust. See `backend/README.md` for how it is protected.

## On the internet

Invited people record themselves from anywhere. They see only their own clips; you see everything,
train and use Live. The dashboard goes on Vercel and the API, with the pipeline inside it, on one
server with Docker. Both need addresses under one domain, such as `app.example.com` and
`api.example.com`: browsers block the sign-in cookie on a plain `vercel.app` address.

**Before inviting anyone**, have the wording on the Join page checked for where they live: movement
and faces can count as biometric data. Decide how long recordings are kept, and use a server with an
encrypted disk.

1. Point `api.example.com` at the server, with ports 80 and 443 open.
2. On the server, clone this repository with its submodules, as above. Then, in its folder:

   ```sh
   cp .env.example .env              # and set both addresses
   docker compose up -d --build
   docker compose exec api python -m demo_api.hosted owner-link
   ```

3. Deploy `frontend/` to Vercel with `NEXT_PUBLIC_API_URL=https://api.example.com`, and give it the
   address `app.example.com`.
4. Open the owner link, add activities, then use **Invite someone** on the People page.

Lost a signed-in device? Add `--revoke` to the last command: it signs out every owner browser.

Nothing is backed up. If you add backups, deleting a person must reach those too.

## On a device

```sh
(cd backend && uv run python -m demo_api.export ../bundle)     # after training
(cd pipeline && uv run cvdevice run ../bundle)                 # camera, no server
```

The bundle holds names and face measurements: treat it as personal data.
