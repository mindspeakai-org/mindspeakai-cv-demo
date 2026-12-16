# Activity and style recognition demo

See [PLAN.md](PLAN.md) for the plan and progress.

`frontend/`, `backend/` and `pipeline/` are separate git repositories, checked out side by side.
This repository holds only the plan and the script that starts them.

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

## On a device

```sh
(cd backend && uv run python -m demo_api.export ../bundle)     # after training
(cd pipeline && uv run cvdevice run ../bundle)                 # camera, no server
```

The bundle holds names and face measurements: treat it as personal data.
