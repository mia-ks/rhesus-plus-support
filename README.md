# rhesus-plus-support

An Android client for the Polyfrost Plus support desk, written only in Blood. It's a fork of
[NotTheSoul/Support](https://github.com/NotTheSoul/Support), the Kotlin app: the same job and the same backend,
with all of the code written anew. The Kotlin code is still in the history.

It's for Polyfrost's support staff. Without an account that has support access there is nothing to see, but
the mock backend below shows all of it with made-up tickets.

There is no Java, Kotlin or C in it: Android starts the Blood library through its own `NativeActivity`.
It runs on 64-bit ARM phones with Android 11 or newer.

## Build

    tools/apk.sh            build/support.apk
    tools/apk.sh --mock     build/mock.apk, a second app that talks to tools/mock.py

It needs Blood 0.0.24, the Android SDK (platform 35, build-tools, NDK) and a JDK for the packing tools.
The first build makes a key of its own in `build/debug.keystore`. Keep it: Android only updates an app that
was signed with the same key.

## Try it without an account

    python3 tools/mock.py            a made-up backend on port 8931
    tools/run.sh --mock              builds, installs and opens it on the emulator `emulator-5554`

`tools/run.sh` and `tools/tour.sh` tap around with [agent-device](https://github.com/callstack/agent-device). Without it, install
`build/mock.apk` by hand.

The videos in its tickets are made with `ffmpeg`.

A message with "fail" in it is refused, and "ping" gets an answer from the player.

## Test

    tools/b test --release

`app_tests.blood` opens every page and sheet and taps around in them, with whole answers, with fields
missing, and with empty ones. The answers come from `tests/answers.json`, which
`python3 tools/mock.py 8947 --dump tests/answers.json` writes again after the mock changed.

## How it is put together

- `host.blood` is Android's main thread: the window, the keyboard's text box, permissions.
- `loop.blood` is the app's thread. It owns `App` and draws.
- `net.blood` has the threads that load, upload and listen for live updates.
- `app.blood` is the app without a phone: what happened goes in, `Vec<Out>` comes out, and `draw` only needs a `Canvas`.
- `ui.blood`, `touch.blood`, `text.blood` are what the pages are made of.
- `log.blood` reads game logs and crash reports, `spark.blood` reads Spark profiles, `film.blood` and `filming.blood` play videos.

## What it can't do

- Notify while it's closed. The backend only pushes to browsers.
- Upload a test build. That needs Android's file picker, which only answers to Java code.

## From others

Icons are from [Lucide](https://lucide.dev), the fonts are Plus Jakarta Sans and JetBrains Mono. Their licences are
in `licences/`. The snowflake is Polyfrost's logo.
