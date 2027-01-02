#!/usr/bin/env python3
"""A pretend backend with made-up tickets, for trying the app without touching anything real.

    tools/mock.py [port] [--slow MS] [--sign-in SECONDS]     then: tools/run.sh --mock

It keeps changes in memory, sends live updates, and stands in for Microsoft and Xbox at sign-in.
--sign-in: how long Microsoft takes to pass on that the code was confirmed.
"""
import base64, json, queue, random, re, struct, sys, threading, time, uuid, zlib
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

R = random.Random(7)
ME = 4
lock = threading.RLock()
streams = []
approved = 0


def iso(mins=0):
    return (datetime.now(timezone.utc) + timedelta(minutes=mins)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def uid():
    return str(uuid.UUID(int=R.getrandbits(128), version=4))


def png(w, h, kind):
    rows = b""
    for y in range(h):
        rows += b"\0" + b"".join(bytes(kind(x / w, y / h)) for x in range(w))
    def part(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")


STAFF = [
    dict(id=4, name="Tester", uuid="00000000-0000-4000-8000-000000000004", permissions=1, away=False, away_until=None, away_note=None, claims=2),
    dict(id=5, name="Juniper", uuid="00000000-0000-4000-8000-000000000005", permissions=0, away=False, away_until=None, away_note=None, claims=4),
    dict(id=6, name="Marlow", uuid="00000000-0000-4000-8000-000000000006", permissions=0, away=True, away_until=iso(600), away_note="Exams", claims=0),
    dict(id=7, name="Okapi", uuid="00000000-0000-4000-8000-000000000007", permissions=0, away=False, away_until=None, away_note=None, claims=1),
]
PROJECTS = [
    dict(id="oneconfig", slug="oneconfig", name="OneConfig", github_repo="Example/OneConfig", release_source="modrinth", release_ref="oneconfig", in_oneclient_bundles=True, mod_ids=["oneconfig"], keywords=["config", "gui"], maintainer_ids=[5], maintainer_names=["Juniper"], archived=False, open_issues=3, filed_today=1, daily_cap=5, agent_mode="send", last_release="1.4.31"),
    dict(id="polyplus", slug="polyplus", name="PolyPlus", github_repo="Example/PolyPlus", release_source="self", release_ref=None, in_oneclient_bundles=True, mod_ids=["polyplus"], keywords=["cosmetics"], maintainer_ids=[4, 7], maintainer_names=["Tester", "Okapi"], archived=False, open_issues=1, filed_today=0, daily_cap=5, agent_mode="draft", last_release="2.0.4"),
    dict(id="oneclient", slug="oneclient", name="OneClient", github_repo="Example/OneClient", release_source="oneclient_bundles", release_ref=None, in_oneclient_bundles=False, mod_ids=[], keywords=["launcher"], maintainer_ids=[7], maintainer_names=["Okapi"], archived=False, open_issues=0, filed_today=0, daily_cap=5, agent_mode=None, last_release="1.1.0"),
]
PLAYERS = ["Quartzwing", "pebble_ash", "NovaFinch", "Tidewalker", "moss.and.fern", "Zephyrine", "KettleKorn", "Brambleby", "Lumenfall", "saltmarsh", "Ferrisel", "Wickerbasket"]
SUBJECTS = [
    ("Game crashes when I open the OneConfig menu", "crash", "oneconfig"), ("Cape doesn't show up in game", "cosmetics_store", "polyplus"),
    ("FPS drops to 20 after the update", "performance", "oneconfig"), ("How do I move the keystrokes HUD?", "how_to", "oneconfig"),
    ("Launcher stuck on \"Preparing instance\"", "bug", "oneclient"), ("Bought the wrong cosmetic, can I swap it?", "cosmetics_store", "polyplus"),
    ("Помогите, игра не запускается", "crash", "oneclient"), ("Can't link my Minecraft account", "account", "polyplus"),
    ("Settings reset every time I restart", "bug", "oneconfig"), ("Feature idea: per-server HUD layouts", "feature_request", "oneconfig"),
    ("Black screen with shaders on", "bug", "oneconfig"), ("Emotes don't play for other people", "cosmetics_store", "polyplus"),
]
MODS = "Removed mods (2):\n\tblur-6.3.1.jar\n\tmapwriter-0.18.0.jar\nExternal mods (6):\n\tkrypton 0.2.8 (krypton-0.2.8.jar)\n\tlanternlight 2.4.0+1.21.11 (lanternlight-fabric-2.4.0+1.21.11.jar)\n\tpaperdoll 1.0.3 (paperdoll-1.0.3.jar)\n\tquickstack 3.1.0 (quickstack-3.1.0.jar)\n\tweatherglass 0.9.1 (weatherglass-0.9.1.jar)\n\tmapwriter 0.19.2 (mapwriter-0.19.2.jar)"
CRASH = """---- Minecraft Crash Report ----
// Oops.

Time: 2026-12-30 12:41:02
Description: Rendering screen

java.lang.NullPointerException: Cannot invoke "org.polyfrost.example.Page.draw()" because "this.page" is null
\tat knot//org.polyfrost.example.ConfigScreen.render(ConfigScreen.java:214)
\tat knot//org.example.krypton.ScreenHook.handler$abc000$krypton$onRender(ScreenHook.java:31)
\tat knot//net.minecraft.client.gui.screens.Screen.renderWithTooltip(Screen.java:118)
\tat knot//net.minecraft.client.Minecraft.runTick(Minecraft.java:1187)
\tat java.base/java.lang.Thread.run(Thread.java:1583)
Caused by: java.lang.IllegalStateException: page was closed twice
\tat knot//org.polyfrost.example.Page.close(Page.java:88)
\t... 12 more


A detailed walkthrough of the error, its code path and all known details is as follows:
---------------------------------------------------------------------------------------

-- System Details --
Details:
\tMinecraft Version: 1.21.11
\tOperating System: Windows 11 (amd64) version 10.0
\tJava Version: 25.0.5.1, Microsoft
\tMemory: 349061144 bytes (332 MiB) / 2380267520 bytes (2270 MiB) up to 4294967296 bytes (4096 MiB)
\tProcessor Name: Example CPU 7 5800
\tMicroarchitecture: Example 4
\tSuspected Mods: OneConfig (oneconfig), Krypton (krypton), Minecraft (minecraft)"""
LAUNCHER = """2026-12-30T11:04:41.367120Z  INFO oneclient_core::logger: OneClient v2.16.1 (release) on windows x86_64
2026-12-30T11:04:42.102120Z  INFO oneclient_java::platform: detected the native CPU architecture arch=X86_64 built_for=X86_64
2026-12-30T11:04:42.102120Z  INFO oneclient_core::gpu: Considering Vulkan GPU gpu="Example GX 4070" device_type=DiscreteGpu
2026-12-30T11:05:08.372598Z  INFO launch_cluster_with{\x1b[3mcluster_id\x1b[0m\x1b[2m=\x1b[0m12}: oneclient_core::game::launch: spawning minecraft process cluster_id=12 java=C:\\java\\javaw.exe jvm_args=29 mc_args=25 cwd=C:\\OneClient\\clusters\\Main world
2026-12-30T11:05:11.839479Z  WARN oneclient_core::content: no compatible version for dependency dep=lanternlight
2026-12-30T11:12:20.839479Z  INFO oneclient_core::game::session: game exited cluster_id=12 played_secs=428 outcome="exit code 1"
2026-12-30T11:12:21.039479Z ERROR oneclient_core::sync: could not upload the crash report error=timed out
"""
LOG = "\n".join(
    ["[12:00:00] [main/INFO]: Loading Minecraft 1.21.11 with Fabric Loader 0.20.1", "[12:00:00] [main/INFO]: Loading 87 mods:", "\t- krypton 0.2.8", "\t- oneconfig 1.4.30",
     "[12:00:09] [Render thread/INFO]: GPU: Example GX 4070 (Vulkan 1.4)", "[12:00:10] [Worker-3/INFO]: OneClient modpack v2.0.774 (Minecraft 1.21.11)", MODS,
     "[12:00:12] [Render thread/ERROR]: Couldn't parse data file example:advancement/a", "[12:00:12] [Render thread/ERROR]: Couldn't parse data file example:advancement/b"]
    + [f"[12:{i // 60 % 60:02d}:{i % 60:02d}] [Render thread/{'WARN' if i % 17 == 0 else 'INFO'}]: (Minecraft) Loaded chunk section {i} with {i * 7 % 300} quads and {i * 13 % 90} block entities in region r.{i % 9}.{i % 5}" for i in range(2400)]
    + ["[12:40:31] [Render thread/ERROR]: Failed to load model example:item/lantern.json", "java.lang.IllegalStateException: zip file closed", "[12:40:31] [Render thread/ERROR]: Failed to load model example:item/torch.json", "java.lang.IllegalStateException: zip file closed", "[12:41:02] [Render thread/ERROR]: Unreported exception thrown!", "java.lang.NullPointerException: Cannot invoke \"org.polyfrost.example.Page.draw()\" because \"this.page\" is null",
       "\tat org.polyfrost.example.ConfigScreen.render(ConfigScreen.java:214)", "\tat net.minecraft.client.Minecraft.runTick(Minecraft.java:1187)", "Caused by: java.lang.IllegalStateException: page was closed twice", "\t... 12 more", CRASH, "[12:41:03] [Render thread/ERROR]: Minecraft ran into a problem! Report saved to: crash-reports/crash-2026-12-30_12.41.02-client.txt"]
)


def pb(n, v):
    """One protobuf field: whole numbers, floats as doubles, lists of either packed, and text or messages by their bytes."""
    def vi(x):
        out = b""
        while x > 127: out += bytes([x & 127 | 128]); x >>= 7
        return out + bytes([x])
    if isinstance(v, bool): v = int(v)
    if isinstance(v, int): return vi(n << 3) + vi(v)
    if isinstance(v, float): return vi(n << 3 | 1) + struct.pack("<d", v)
    if isinstance(v, str): v = v.encode()
    if isinstance(v, list): v = b"".join(struct.pack("<d", x) if isinstance(x, float) else vi(x) for x in v)
    return vi(n << 3 | 2) + vi(len(v)) + v


def spark():
    """A made-up profile of a client with two mods, one of them slow, on a computer whose memory is full."""
    def tree(name, total, spec):
        nodes = []
        def add(cls, method, t, *kids):
            refs = [add(*k) for k in kids]
            nodes.append(pb(3, cls) + pb(4, method) + pb(6, 10 + len(nodes)) + pb(8, [t * total * .4, t * total * .6]) + (pb(9, refs) if refs else b""))
            return len(nodes) - 1
        roots = [add(*s) for s in spec]
        return pb(2, pb(1, name) + b"".join(pb(3, n) for n in nodes) + pb(4, [total * .4, total * .6]) + pb(5, roots))
    mc, ex, kr = "net.minecraft.client.", "org.polyfrost.example.", "org.example.krypton."
    main = tree("Render thread", 90000.0, [("java.lang.Thread", "run", 1.0, (mc + "Minecraft", "run", 1.0, (mc + "Minecraft", "runTick", 1.0,
        (mc + "renderer.GameRenderer", "render", .82,
            (mc + "renderer.GameRenderer", "wrapOperation$abc000$krypton$renderSlower", .46, (kr + "Lanterns", "update", .44, ("java.util.HashMap", "getNode", .2), (kr + "Light", "spread", .21))),
            (mc + "gui.Gui", "render", .22, (ex + "Hud", "draw", .17, (ex + "Text", "measure", .11)), (mc + "gui.Font", "draw", .04)),
            (mc + "renderer.LevelRenderer", "renderEntities", .12)),
        ("com.mojang.blaze3d.systems.RenderSystem", "flipFrame", .14, ("org.lwjgl.glfw.GLFW", "glfwSwapBuffers", .13)), (mc + "Minecraft", "tick", .03))))])
    idle = tree("Example worker (x4)", 360000.0, [("java.lang.Thread", "run", 1.0, ("jdk.internal.misc.Unsafe", "park", .7), (ex + "Mesh", "build", .3))])
    start = int(time.time() * 1000) - 7_200_000
    gb = 1 << 30
    roll = lambda *x: b"".join(pb(i + 1, float(v)) for i, v in enumerate(x))
    plat = pb(1, pb(1, pb(1, int(3.7 * gb)) + pb(2, 4 * gb) + pb(4, 4 * gb))) + pb(3, 900000) + pb(4, roll(17.1, 18.9, 19.4) + pb(4, 20)) + pb(5, pb(1, roll(21, 310, 4, 17, 61))) + pb(8, pb(1, 412))
    system = pb(1, pb(1, 12) + pb(2, roll(.31, .3)) + pb(3, roll(.64, .6)) + pb(4, "Example CPU 7 5800")) + pb(2, pb(1, pb(1, int(15.2 * gb)) + pb(2, 16 * gb))) + pb(3, pb(1, "G1 Young Generation") + pb(2, pb(1, 210) + pb(2, 9.5) + pb(3, 3000))) \
        + pb(4, pb(1, int(410 * gb)) + pb(2, 512 * gb)) + pb(5, pb(1, "amd64") + pb(2, "Windows 11") + pb(3, "10.0")) + pb(6, pb(1, "Example") + pb(2, "25.0.5") + pb(4, "-Xmx4096m -XX:+UseG1GC")) + pb(7, 960000)
    src = lambda i, n, v: pb(13, pb(1, i) + pb(2, pb(1, n) + pb(2, v)))
    meta = pb(1, pb(1, 1) + pb(2, "Quartzwing")) + pb(2, start) + pb(3, 4000) + pb(7, pb(1, 1) + pb(2, "Fabric") + pb(3, "0.20.1") + pb(4, "1.21.11")) + pb(8, plat) + pb(9, system) + pb(11, start + 90000) + pb(12, 1620) \
        + src("krypton", "Krypton", "0.2.8") + src("oneconfig", "OneConfig", "1.4.30") + src("org_example_library", "Library", "1.0")
    win = lambda i, at, tps, worst: pb(7, pb(1, i) + pb(2, pb(1, 600) + pb(3, .6) + pb(4, tps) + pb(5, 17.0) + pb(6, worst) + pb(8, 400) + pb(11, start + at) + pb(12, start + at + 45000) + pb(13, 45000)))
    return pb(1, meta) + main + idle + b"".join(pb(3, pb(1, c) + pb(2, m)) for c, m in [(kr + "Lanterns", "krypton"), (kr + "Light", "krypton"), (ex + "Hud", "oneconfig"), (ex + "Text", "oneconfig")]) + pb(6, [1, 2]) + win(1, 0, 19.8, 60.0) + win(2, 45000, 17.1, 310.0)


SPARK_CODE = "abCDe12345"
SPARK = spark()
files = {}
tickets = {}
extra = {}


def msg(t, kind, text, mins, name=None, **more):
    x = extra[t["id"]]
    m = dict(id=x["seq"], ticket_id=t["id"], author_kind=kind, author_user_id=None, author_name=name, channel=t["source"], content=text, internal=False, to_agent=False, macro_id=None, delivery="sent",
             draft_state=None, draft_actions=None, awaiting_choice=False, reply_to_id=None, on_discord=t["source"] == "discord", attachment_ids=[], created_at=iso(-mins), queued_at=None, edited_at=None, deleted_at=None)
    x["seq"] += 1
    m.update(more)
    x["messages"].append(m)
    t["last_activity_at"] = t["updated_at"] = m["created_at"]
    return m


def event(t, kind, mins, actor=None, **data):
    x = extra[t["id"]]
    x["events"].append(dict(id=len(x["events"]) + 1, kind=kind, actor_user_id=actor, actor_name=next((s["name"] for s in STAFF if s["id"] == actor), None), data=data, created_at=iso(-mins)))


def file(t, m, name, kind, body, ctype):
    f = dict(id=uid(), message_id=m["id"], kind=kind, storage="stored", file_name=name, content_type=ctype, size_bytes=len(body), redacted=kind != "screenshot", download_only=False, ready=True, gone_at=None, created_at=m["created_at"])
    files[f["id"]] = (body, ctype)
    extra[t["id"]]["attachments"].append(f)
    m["attachment_ids"].append(f["id"])
    return f


def big_png():
    """As big as a real screenshot: noise doesn't get smaller."""
    r = random.Random(4)
    return png(1920, 1080, lambda x, y: (r.randrange(256), int(200 * x), int(200 * y)))


STARTUP = """[00:01:10] [main/INFO]: Loading Minecraft 1.8.9 with Fabric Loader 0.20.1
[00:01:10] [main/INFO]: Loading 213 mods:
[00:01:14] [main/ERROR]: Minecraft has crashed!
java.lang.NoClassDefFoundError: com/example/api/ClientCommandEvents
\tat net.fabricmc.loader.impl.game.minecraft.MinecraftGameProvider.launch(MinecraftGameProvider.java:506)
\tat com.example.menu.ExampleMenu.onInitializeClient(ExampleMenu.java:41)
Caused by: java.lang.ClassNotFoundException: com.example.api.ClientCommandEvents
\tat net.fabricmc.loader.impl.launch.knot.KnotClassDelegate.loadClass(KnotClassDelegate.java:226)
\t... 12 more
"""


def clip(name, size, turn=0):
    """A made-up video with a clock in it, or nothing on a computer without ffmpeg. `turn`: filmed with the phone on its side."""
    import subprocess, tempfile, shutil
    if not shutil.which("ffmpeg"): return b""
    with tempfile.TemporaryDirectory() as at:
        run = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
        run("-f", "lavfi", "-i", f"testsrc2=s={size}:r=30:d=12", "-f", "lavfi", "-i", "sine=frequency=330:d=12", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "34", "-c:a", "aac", "-movflags", "+faststart", at + "/a.mp4")
        if turn: run("-display_rotation", str(turn), "-i", at + "/a.mp4", "-c", "copy", at + "/b.mp4")
        return open(at + ("/b.mp4" if turn else "/a.mp4"), "rb").read()


def make(i, own, status="open", age=60, assignee=None):
    s, cat, pr = SUBJECTS[i % len(SUBJECTS)]
    who = PLAYERS[i % len(PLAYERS)]
    t = dict(id=uid(), number=500 + i, subject=s, status=status, category=cat, source=["discord", "ingame", "launcher"][i % 3], ownership=own, assignee_id=assignee, assignee_name=next((x["name"] for x in STAFF if x["id"] == assignee), None),
             contact_id=f"c{i % len(PLAYERS)}", contact_name=who, priority=1 if i % 9 == 0 else 0, tags=["vip"] if i % 7 == 0 else [], language="ru" if "Пом" in s else "en", project_ids=[pr], incident_id=None, resolution=None, resolution_detail=None,
             suggested_resolution=None, rating=None, escalated_at=None, escalated_to=None, handover_requests=[], snoozed_until=None, agent_paused_until=None, up_for_grabs_since=iso(-age) if own == "up_for_grabs" else None, unreachable=False, solving=False,
             previous_ticket_id=None, created_at=iso(-age - 30), updated_at=iso(-age), first_response_at=None, resolved_at=None, closed_at=None, handoff_reason=None, last_activity_at=iso(-age), last_agent_action=None, unread=i % 4 == 0,
             owned_at=iso(-age) if assignee else None, owner_last_reply_at=None, releases_at=None, player_says_solved=False, draft_ready=False, info_gathering=False, contact_uuid=f"00000000-0000-4000-8000-{i % len(PLAYERS) + 100:012d}", agent_typing=False)
    extra[t["id"]] = dict(seq=i * 100 + 1, messages=[], events=[], attachments=[], requests=[], release_watches=[], issues=[], test_builds=[], link_approvals=[], watching=i % 5 == 0)
    tickets[t["id"]] = t
    event(t, "created", age + 30)
    m = msg(t, "contact", s + ". It started yesterday and I already tried restarting twice.", age + 29, who)
    if i % 3 == 0:
        file(t, m, "latest.log", "log", LOG.encode(), "text/plain")
    if i in (0, 5):
        file(t, m, "crash-2026-12-30_12.41.02-client.txt", "crash_report", CRASH.encode(), "text/plain")
        file(t, m, "2026-12-30T11-04-41.367120000+02-00.log", "log", LAUNCHER.encode(), "text/plain")
    if i % 4 == 0:
        file(t, m, "screenshot.png", "screenshot", png(320, 180, lambda x, y: (int(40 + 90 * x), int(70 + 100 * y), int(140 + 60 * (1 - x)))), "image/png")
    if i == 0:
        v = msg(t, "contact", "I recorded it, look at the menu", age + 20, who)
        file(t, v, "menu_bug.mp4", "screenshot", clip(v["id"], "1920x1080"), "video/mp4")
        file(t, v, "phone.mov", "screenshot", clip(v["id"], "1280x720", 90), "video/quicktime")
        file(t, v, "long_recording.mp4", "screenshot", clip(v["id"], "640x360"), "video/mp4")["size_bytes"] = 43_000_000
        file(t, v, "broken.mp4", "screenshot", b"not a video", "video/mp4")
        file(t, v, "2026-12-29-1.log", "log", STARTUP.encode(), "text/plain")
        lost = msg(t, "contact", "and a screenshot https://cdn.discordapp.com/attachments/1/2/ran_out.png?ex=1", age + 20, who)
        file(t, lost, "big.png", "screenshot", big_png(), "image/png")
        files.pop(file(t, lost, "not_there.png", "screenshot", b"", "image/png")["id"])
        msg(t, "contact", "https://cdn.discordapp.com/embed/avatars/0.png", age + 19, who)
        gone = msg(t, "contact", "never mind, wrong **screenshot**\nit was another server", age + 19, who)
        gone["deleted_at"] = iso(-age - 17)
        gone = msg(t, "contact", "", age + 18, who)
        file(t, gone, "wrong.png", "screenshot", png(320, 180, lambda x, y: (90, int(70 + 100 * y), 60)), "image/png")
        gone["deleted_at"] = iso(-age - 17)
    return t


# Made-up messages in another language, and what they mean.
ABROAD = [("Hola, el juego se cierra solo cuando abro el menú de OneConfig 😢", "Hi, the game closes by itself when I open the OneConfig menu 😢"),
          ("Ya probé a reinstalarlo dos veces y no cambia nada.\n\nTe mando el registro, a ver si ves algo raro.", "I already tried reinstalling it twice and nothing changes.\n\nI'm sending you the log, maybe you'll see something odd."),
          ("No, sin shaders funciona perfecto. ¡Gracias!", "No, without shaders it works perfectly. Thanks!"),
          ("Помогите, игра не запускается. It started yesterday and I already tried restarting twice.", "Help, the game doesn't start. It started yesterday and I already tried restarting twice.")]
SPOKEN = ["de"]
asked_words = {}


def fill():
    for i in range(5):
        t = make(i, "up_for_grabs", age=[40, 300, 1700, 12, 95][i])
        t["handoff_reason"] = [None, "upset", "requested_human", None, "cannot_solve"][i]
        msg(t, "agent", "Hey! Thanks for the details. Could you send your **latest.log**? You'll find it in `.minecraft/logs`.", 20, "Frost")
        msg(t, "contact", "sent it, please can a person look", 10, t["contact_name"])
        if i in (0, 2): msg(t, "contact", f"and this is the profile https://spark.lucko.me/{SPARK_CODE}", 9, t["contact_name"])
        if i == 0: msg(t, "staff", "Krypton closes the page twice. **Ask them to remove it** before anything else.", 8, "Juniper", author_user_id=5, internal=True)
    for i in range(5, 8):
        t = make(i, "claimed", age=[2000, 90, 20][i - 5], assignee=ME)
        event(t, "claim", 80, ME)
        msg(t, "staff", "Hi, I'm looking into this now. Which version are you on?\n\n1. Open the launcher\n2. Look at the bottom left", 70, "Tester", author_user_id=ME)
        msg(t, "staff", "They had the same thing in October, see #412", 65, "Juniper", author_user_id=5, internal=True)
        event(t, "category", 64, 5, **{"from": "other", "to": t["category"]})
        event(t, "priority", 64, 5, **{"from": 0, "to": 1})
        if i == 6:
            for text, english in ABROAD[:2]: msg(t, "contact", text, 40, t["contact_name"])
            q = extra[t["id"]]["messages"][-1]["id"]
            msg(t, "staff", "Thanks, that log is the right one. Does it also happen without shaders?", 30, "Tester", author_user_id=ME, reply_to_id=q)
            msg(t, "contact", ABROAD[2][0], 20, t["contact_name"], reply_to_id=q + 1)
            msg(t, "contact", "", 19, t["contact_name"], reply_to_id=1)
            file(t, extra[t["id"]]["messages"][-1], "installer.exe", "other", b"MZ", "application/octet-stream")["download_only"] = True
            t["language"] = "es"
        if i == 7:
            msg(t, "contact", "my server is https://discord.gg/minecraft and I also use https://modrinth.com/mod/sodium", 18, t["contact_name"])
            msg(t, "staff", "Try https://modrinth.com/mod/oneconfig/versions, we also explain it on https://www.youtube.com/@Polyfrost", 17, "Tester", author_user_id=ME)
            msg(t, "contact", "https://discord.gg/ranout99", 16, t["contact_name"])
            msg(t, "staff", "Same as https://github.com/Example/OneConfig/issues/231, watch https://youtu.be/dQw4w9WgXcQ?t=43", 15.8, "Tester", author_user_id=ME, internal=True)
            msg(t, "contact", "I also have https://github.com/CaffeineMC/sodium/pull/4064 and https://github.com/CaffeineMC/sodium", 15.5, t["contact_name"])
            event(t, "issue", 15.7, None, action="created", repo="Example/OneConfig", number=231, url="https://github.com/Example/OneConfig/issues/231")
        msg(t, "contact", "1.21.4 with Fabric. Here is a link https://example.org/logs/abc and it says `NullPointerException`", 15, t["contact_name"])
    for i in range(8, 13):
        t = make(i, "agent", age=[6, 30, 55, 200, 3][i - 8])
        msg(t, "agent", "Thanks for reaching out! Let me check that for you.\n\n- First, close the game\n- Then start it again from OneClient", 5, "Frost")
        t["last_agent_action"] = "Asked for a log"
        if i == 8:
            t["draft_ready"] = True
            msg(t, "agent", "That was a bug in 1.4.30 and it's fixed in **1.4.31**. Update and your settings will stay.", 2, "Frost", internal=True, draft_state="pending", draft_actions=dict(actions=[dict(kind="update", fields=dict(status="resolved", resolution="fixed"))], events=[]))
        if i == 9:
            a = dict(id=uid(), ticket_id=t["id"], message_id=1, url="https://example.net/guide/shaders?ref=support", host="example.net", link_text="this guide", text_names_other_site=False, status="open", reason="It explains the setting they asked about.", decided_by=None, always_allow=False, created_at=iso(-4), expires_at=iso(26), decided_at=None)
            extra[t["id"]]["link_approvals"].append(a)
        if i == 12:
            t["agent_typing"] = True
            extra[t["id"]]["agent_turn_started_at"] = iso(-0.4)
    for i in range(13, 17):
        t = make(i, "claimed", status=["pending", "on_hold", "resolved", "open"][i - 13], age=600 * (i - 12), assignee=5)
        if i == 16:
            t["escalated_at"] = iso(-300)
            t["escalated_to"] = dict(id=ME, name="Tester")
            t["ownership"] = "claimed"
        if t["status"] == "resolved":
            t["resolution"] = "answered"
    for i in range(17, 75):
        make(i, "claimed", status="resolved", age=1000 + i * 90, assignee=5 + i % 3)["resolution"] = "fixed"
    # Enough for a few pages, some of them solved without ever having had an owner or by whoever is signed in.
    for i in range(75, 215):
        age = 30 + (i * 7919) % 20000
        if i % 5 == 0: make(i, "up_for_grabs", status=["resolved", "closed"][i % 2], age=age)["resolution"] = "answered"
        elif i % 11 == 0: make(i, "claimed", status="closed", age=age, assignee=ME)["resolution"] = "fixed"
        else: make(i, "claimed", status=["open", "pending", "on_hold"][i % 3], age=age, assignee=5 + i % 3)


fill()
MACROS = [dict(id=uid(), name=n, body=b, category=c, actions=a, triage=False, kb_url=None, owner_id=None, reviewed_at=None, stale=False, created_by=4, updated_at=iso(-9000), uses=u) for n, b, c, a, u in [
    ("Ask for the log", "Hey {{player}}, could you send your latest.log? It's in `.minecraft/logs`.", "crash", {}, 210), ("Update OneConfig", "Please update OneConfig to the newest version and try again.", "bug", {"resolution": "fixed"}, 90),
    ("Cape not showing", "Capes take up to 10 minutes. Restart the game once and it should be there.", "cosmetics_store", {}, 44), ("Third-party mod", "This comes from another mod. Remove it and see if it still happens.", "crash", {"resolution": "third_party_mod"}, 31)]]
RULES = [dict(id=uid(), name="Cape questions", enabled=True, match=dict(keywords=["cape"], categories=["cosmetics_store"], first_message_only=True), set=dict(tags=["cape"]), macro_id=MACROS[2]["id"], mode="suggest", hits=52, accepted=40, low_accept_rate=False, updated_at=iso(-4000)),
         dict(id=uid(), name="Crash log request", enabled=False, match=dict(categories=["crash"], first_message_only=True), set=dict(requests=["latest_log"]), macro_id=MACROS[0]["id"], mode="auto_reply", hits=9, accepted=1, low_accept_rate=True, updated_at=iso(-8000))]
INCIDENTS = [dict(id=uid(), title="Capes load slowly", project_id="polyplus", status="active", show_banner=True, outage=False, status_url=None, public_message="Capes can take a few minutes right now. We're on it.", fix_message=None, match=dict(keywords=["cape"], first_message_only=True), github_issue_url=None, fixed_in_version=None, fixed_mod_id=None, created_by=5, created_by_name="Juniper", created_at=iso(-240), fixed_at=None, ticket_count=6, unresolved_count=4, unread_count=1, hourly=[0, 1, 0, 2, 3, 1, 0, 0]),
             dict(id=uid(), title="Login servers were down", project_id="oneclient", status="closed", show_banner=False, outage=True, status_url=None, public_message="Logging in failed for an hour.", fix_message="It works again.", match=dict(first_message_only=True), github_issue_url=None, fixed_in_version=None, fixed_mod_id=None, created_by=4, created_by_name="Tester", created_at=iso(-9000), fixed_at=iso(-8900), ticket_count=21, unresolved_count=0, unread_count=0, hourly=[])]
ISSUES = [dict(id=uid(), project_id="oneconfig", repo="Example/OneConfig", number=231, url="https://github.com/Example/OneConfig/issues/231", title="Crash when a page is closed twice", state="open", draft_reason=None, fields=dict(title="Crash when a page is closed twice", summary="The menu crashes.", steps=["Open the menu", "Close it twice"], expected="It closes", actual="It crashes", versions="1.4.31", logs=None), created_at=iso(-3000), filed_at=iso(-3000), ticket_count=4, ticket_ids=[], ticket_numbers=[500, 506]),
          dict(id=uid(), project_id="polyplus", repo="Example/PolyPlus", number=None, url=None, title="Emotes only play for the owner", state="draft", draft_reason="mode", fields=dict(title="Emotes only play for the owner", summary="Others don't see emotes.", steps=["Play an emote"], expected="Others see it", actual="They don't", versions="2.0.4", logs=None), created_at=iso(-500), filed_at=None, ticket_count=2, ticket_ids=[], ticket_numbers=[511])]
# The ticket with the links has a bug that is still open.
extra[list(tickets)[7]]["issues"].append(dict(ISSUES[0]))
CRASHES = [dict(fingerprint="f%02d" % i, project_id="oneconfig", exception=e, top_frame=f, frames=[f, "net.minecraft.client.Minecraft.runTick"], tickets_7d=9 - i * 3, tickets_30d=20 - i * 5, players=12 - i * 2, versions=dict(project={"1.4.31": 9, "1.4.30": 4}, minecraft={"1.21.4": 10}), first_seen_at=iso(-20000), last_seen_at=iso(-40 * (i + 1)), issue=dict(id=ISSUES[0]["id"], repo="Example/OneConfig", number=231, title=ISSUES[0]["title"], state="open", url=ISSUES[0]["url"]) if i == 0 else None, ignored_at=None, tickets_since_ignored=0, came_back=False, newest_ticket_id=None) for i, (e, f) in enumerate([("java.lang.NullPointerException", "org.polyfrost.example.ConfigScreen.render"), ("java.lang.OutOfMemoryError", "org.polyfrost.example.Texture.upload"), ("java.util.ConcurrentModificationException", "org.polyfrost.example.Hud.tick")])]
BUILDS = [dict(id=uid(), ticket_id=None, ticket_number=505 + i, contact_name=n, project_id="oneconfig", project_name="OneConfig", label=f"OneConfig 1.4.32 try {i + 1}", file_name="oneconfig-1.4.32-test.jar", sha256="0" * 64, size_bytes=4200000, uploaded_by=5, uploaded_by_name="Juniper", target_version="1.4.32", mod_id=None, bad=False, bad_reason=None, released_at=None, created_at=iso(-300 * (i + 1)), expires_at=iso(20000), sent_at=iso(-299), results=r, installs=[dict(contact_id="c", contact_name=n, instance_id=None, action="installed", reason=None, updated_at=iso(-200))])
          for i, (n, r) in enumerate([("Zephyrine", None), ("KettleKorn", dict(fixed=1, still_broken=0, new_problem=0, no_answer=0)), ("Brambleby", dict(fixed=0, still_broken=1, new_problem=0, no_answer=0))])]
ARTICLES = [dict(id=uid(), path=f"docs/{t.lower().replace(' ', '-')}.md", title=t, category=c, keywords=[], url="https://example.org/docs", last_commit_at=iso(-90000), confirmed_by=5, confirmed_at=iso(a), fresh=a > -100000) for t, c, a in [("Install OneConfig", "how_to", -5000), ("Link your account", "account", -300000), ("Move the HUD", "how_to", -9000)]]
GRANTS = [dict(id="g1", client=dict(id="c1", name="Example desktop client", uri=None), scope="support", limits=dict(read_only=True, areas=["tickets", "macros"]), created_at=iso(-9000), last_used_at=iso(-60)), dict(id="g2", client=dict(id="c2", name="Example script", uri=None), scope="support", limits=None, created_at=iso(-90000), last_used_at=iso(-6000))]
NOTIFY = dict(new_ticket=dict(enabled=True, projects=[]), owner_reply=True, assigned=True, mention=True, escalation=True, release_warning=True, overdue=False, delivery_failed=True, alert=False, test_build_result=True, issue_alert=False, admin_alert=False)
STATUS = dict(away_until=None, away_note=None)
AGENT = dict(enabled=True, mode="draft", categories={"crash": "send", "appeal": "off"}, category_modes={"crash": "send", "appeal": "off"}, project_modes={}, projects={}, caps=dict(replies_per_ticket=12, ownership_days=3, turns_per_contact_per_day=30, turns_per_hour=200, linked_first_percent=20), budgets=dict(turn_tokens=60000, turn_log_bytes=200000, ticket_tokens=400000, ticket_log_bytes=900000), pause_minutes=30, link_approval_timeout_minutes=30, queue_max_per_contact=3, watchdog_minutes=6, error_trip=5, pacing=dict(step1=50, step2=75, step3=90), link_allowlist=["polyfrost.org", "modrinth.com"], shared_hosts=["pastebin.com"], human_only_keywords=["refund"], money_patterns=[], secret_patterns=[], screening=dict(jailbreak_list=[], cutoff_flags=3, cutoff_window_days=7, cutoff_days=3), key_pool=[], overflow=False, persona_test=False, pacing_step=0, spend_today_usd=3.42, budget_today_usd=20)
images = {}


def summary(t):
    return t


def detail(t):
    x = extra[t["id"]]
    v = dict(t)
    v.update(view="full", can_manage=True, can_note=True, client_info=dict(source="game", mc_version="1.21.4", loader="fabric", polyplus_version="2.0.4", os="Windows 11", arch="x86_64", java="21.0.3", renderer="opengl", gpu_vendor="Example", gpu_model="GX 4070", allocated_ram_mb=4096, system_ram_mb=16384, launcher="OneClient", polyfrost_mods=[dict(id="oneconfig", version="1.4.30"), dict(id="polyplus", version="2.0.4")], third_party_mod_count=23),
             log_summary=dict(kind="game_log", attachment_id=x["attachments"][0]["id"], file_name="latest.log", exception=dict(type="java.lang.NullPointerException", message="Cannot invoke \"Page.draw()\" because \"this.page\" is null", at="org.polyfrost.example.ConfigScreen.render"), suspected=dict(id="krypton", name="Krypton", version="0.2.8"), signatures=["config-double-close"], fingerprint="f00", mods=dict(player_added=[dict(id=a) for a in ["sodium", "krypton", "iris", "modmenu"]])) if x["attachments"] and x["attachments"][0]["kind"] == "log" else None,
             agent_notes="Player is on 1.4.30, the fix is in 1.4.31." if t["ownership"] != "agent" else None, persona="Frost", ai_disclosed=True,
             contact=dict(id=t["contact_id"], display_name=t["contact_name"], discord_user_id="100000000000000%03d" % (t["number"] % 100), linked=t["number"] % 2 == 0, blocked_until=None, block_reason=None, created_at=iso(-90000), discord_username=t["contact_name"].lower(), guild_joined_at=iso(-400000)),
             user=dict(id=t["number"], uuid=t["contact_uuid"], username=t["contact_name"], created_at=iso(-80000), first_login_at=iso(-80000), blacklisted=False) if t["number"] % 2 == 0 else None)
    v.update({k: x[k] for k in x if k != "seq"})
    return v


def tell(name, **data):
    with lock:
        for q in list(streams):
            q.put((name, data))


def feed():
    out = []
    for t in tickets.values():
        r = []
        if t["ownership"] == "up_for_grabs" and t["status"] == "open": r.append("up_for_grabs")
        if t["draft_ready"]: r.append("draft_ready")
        if t["number"] in (513, 514): r.append("flagged")
        if t["escalated_at"]: r.append("escalated")
        ap = next((a for a in extra[t["id"]]["link_approvals"] if a["status"] == "open"), None)
        if ap: r.append("link_approval")
        if r:
            since = t["up_for_grabs_since"] or t["last_activity_at"]
            hours = (time.time() - datetime.fromisoformat(since.replace("Z", "+00:00")).timestamp()) / 3600
            out.append(dict(kind="ticket", ticket=dict(summary=t, reasons=r, waiting_since=since, overdue=dict(hours=int(hours), label=f"Waiting {int(hours)} h") if hours > 4 and t["ownership"] == "up_for_grabs" else None, link_approval_id=ap and ap["id"], draft_message_id=None, flag=None, asked=None, entered_at=since, at=since)))
    out.append(dict(kind="alert", alert=dict(id="a1", kind="agent_cap_paused", data=dict(cause="hourly_cap", turns_last_hour=200, cap=200, handed_off=3), created_at=iso(-22), resolved_at=None)))
    return out


REVIEWS = []
def reviews():
    """One about a single reply in the middle of a long conversation, one about a whole ticket, one that was judged already."""
    ts = list(tickets.values())
    t = ts[10]
    for i in range(14):
        m = msg(t, "agent", ["Could you try it without the resource packs?", "Update to **1.4.31**, that fixes it.", "Does it also happen in a new world?"][i % 3], 190 - i * 9, "Frost")
        if i == 7: said = m
        msg(t, "contact", ["Same thing", "I'm on that version already, it still happens every time I open the menu", "yes"][i % 3], 186 - i * 9, t["contact_name"])
    # Solved by Frost, opened again by the player, and then handed over.
    s = ts[11]
    msg(s, "agent", "Which version of the mod do you have?", 190, "Frost"); msg(s, "contact", "the newest one", 180, s["contact_name"])
    msg(s, "agent", "Then it's the resource pack. Remove it and it works again.", 120, "Frost")
    event(s, "status", 119, None, **{"from": "open", "to": "resolved", "reason": "agent", "resolution": "answered"})
    msg(s, "contact", "I don't have any resource packs", 50, s["contact_name"])
    event(s, "status", 50, None, **{"from": "resolved", "to": "open", "reason": "contact_reply"})
    msg(s, "agent", "I've passed this to the team. A person will reply here.", 49, "Frost"); msg(s, "contact", "ok thanks", 45, s["contact_name"])
    for i in range(6): msg(s, "contact", "It also happens in a new world, and after a restart", 40 - i, s["contact_name"])
    base = dict(flag_kind=None, note=None, message_id=None, message_content=None, created_by=None, created_by_name=None, verdict=None, fix_note=None, reviewed_by=None, reviewed_at=None,
                persona="Frost", arm="F", model="example-model-5", prompt_version="agent-v7-2026-12-22", resolution="third_party_mod", rating=1)
    REVIEWS.append({**base, "id": "r1", "ticket_id": t["id"], "source": "flag", "flag_kind": "wrong", "note": "It isn't fixed there.", "created_by": 5, "created_by_name": "Juniper", "message_id": said["id"], "message_content": said["content"], "created_at": iso(-60)})
    REVIEWS.append({**base, "id": "r2", "ticket_id": s["id"], "source": "reopen", "created_at": iso(-30)})
    REVIEWS.append({**base, "id": "r3", "ticket_id": ts[9]["id"], "source": "sample", "created_at": iso(-900), "verdict": "wrong", "fix_note": "Macro edit: It asks for the log first.", "reviewed_by": 5, "reviewed_at": iso(-300)})


reviews()


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        if "-v" in sys.argv: super().log_message(*a)

    def send(self, v=None, status=200, raw=None, ctype="application/json", heads=()):
        b = raw if raw is not None else (b"" if v is None else json.dumps(v).encode())
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        for k, x in heads: self.send_header(k, x)
        self.end_headers()
        self.wfile.write(b)

    def fail(self, status, code, message=""):
        self.send(dict(error=code, message=message), status)

    def do(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try: body = json.loads(raw) if raw[:1] in b"{[" and raw else {}
        except ValueError: body = {}
        if SLOW: time.sleep(SLOW / 1000)
        print(self.command, self.path[:150], raw[:300].decode("utf8", "replace") if raw[:1] == b"{" else f"({n} bytes)" if n else "", flush=True)
        if u.path.startswith("/other/"): return self.other(u.path, raw)
        if u.path == "/v1/dashboard/login": return self.send(dict(ok=True), heads=[("Set-Cookie", "__Host-plus_session=mock; Path=/; Max-Age=43200; Secure; HttpOnly")])
        if u.path == "/v1/dashboard/logout": return self.send(status=204)
        if self.headers.get("Authorization") != "Bearer mock": return self.fail(401, "unauthorized")
        if u.path == "/v1/me": return self.send(dict(uuid=STAFF[0]["uuid"], username="Tester", permissions="1"))
        if u.path == "/v1/oauth/grants": return self.send(GRANTS)
        if u.path.startswith("/v1/oauth/grants/"):
            GRANTS[:] = [g for g in GRANTS if g["id"] != u.path.rsplit("/", 1)[1]]
            return self.send(status=204)
        p = u.path.removeprefix("/v1/admin/support")
        if p == "/events": return self.events()
        with lock: self.route(self.command, p, q, body, raw)

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do

    def other(self, path, raw):
        global approved
        if path.endswith("/devicecode"):
            approved = 0
            return self.send(dict(device_code="d", user_code="MOCK1234", verification_uri=f"http://{self.headers['Host']}/other/www.microsoft.com/link", interval=5, expires_in=900))
        if path.endswith("/link"):
            return self.page("<h1>Mock Microsoft</h1><form action='/other/www.microsoft.com/done'><input name=code autofocus placeholder='Enter code'><button>Allow access</button></form>")
        if path.endswith("/done"):
            if parse_qs(urlparse(self.path).query).get("code") != ["MOCK1234"]: return self.page("<h1>That code is wrong</h1>")
            approved = time.time() + WAIT
            return self.page("<h1>You're all set</h1><p>Go back to the app.")
        if path.endswith("/token"):
            if not approved or time.time() < approved: return self.send(dict(error="authorization_pending"), status=400)
            return self.send(dict(access_token="ms"))
        if path.endswith("/authenticate"): return self.send(dict(Token="xbl", DisplayClaims=dict(xui=[dict(uhs="1")])))
        if path.startswith("/other/spark-usercontent.lucko.me/"): return self.send(raw=SPARK, ctype="application/x-spark-sampler") if path.endswith(SPARK_CODE) else self.fail(404, "")
        # Public ones, as those sites answered on 2026-12-31.
        if path == "/other/discord.com/api/v10/invites/minecraft": return self.send(dict(code="minecraft", guild=dict(id="302094807046684672", name="MINECRAFT", icon="609118c211aaf1a958503decd4e6e760"), approximate_member_count=4529793, approximate_presence_count=411561))
        if path == "/other/api.modrinth.com/v2/project/sodium": return self.send(dict(title="Sodium", downloads=272577297, project_type="mod", icon_url="https://cdn.modrinth.com/data/AANobbMI/295862f4724dc3f78df3447ad6072b2dcd3ef0c9_96.webp"))
        if path == "/other/api.modrinth.com/v2/project/oneconfig": return self.send(dict(title="OneConfig", downloads=2895546, project_type="mod", icon_url="https://cdn.modrinth.com/data/AibBIVmj/073a92ecc8bb5650456758f1a58990801de64db5_96.webp"))
        if path == "/other/www.youtube.com/oembed": return self.send(dict(title="Rick Astley - Never Gonna Give You Up (Official Video) (4K Remaster)", author_name="Rick Astley", type="video"))
        if path == "/other/api.github.com/repos/CaffeineMC/sodium/issues/4064": return self.send(dict(number=4064, title="Russian localization", state="closed", state_reason=None, draft=False, pull_request=dict(merged_at=None)))
        if path == "/other/api.github.com/repos/CaffeineMC/sodium": return self.send(dict(name="sodium", full_name="CaffeineMC/sodium", stargazers_count=5913, owner=dict(login="CaffeineMC", avatar_url="https://avatars.githubusercontent.com/u/78509697?v=4")))
        if path == "/other/m.youtube.com/@Polyfrost": return self.page('<meta property="og:title" content="Polyfrost"><meta property="og:image" content="https://yt3.googleusercontent.com/qYiQMJSv8D2B2qnfoRZeJR6z4iZRQzie_HpJfXPTGfdoCnh1NOIh_sp9RzUbm5zRFtn7JzxeLzg=s900-c-k-c0x00ffffff-no-rj"><script>\\x22metadataParts\\x22:\\x5b\\x7b\\x22text\\x22:\\x7b\\x22content\\x22:\\x227.37K subscribers\\x22\\x7d</script>')
        if path.endswith("/xsts/authorize"): return self.send(dict(Token="xsts", DisplayClaims=dict(xui=[dict(uhs="1")])))
        self.fail(404, "not_found")

    def page(self, body):
        self.send(raw=f"<!doctype html><meta name=viewport content='width=device-width'>{body}".encode(), ctype="text/html; charset=utf-8")

    def events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        me = queue.Queue()
        with lock: streams.append(me)
        try:
            self.wfile.write(b": hello\n\n"); self.wfile.flush()
            while True:
                try:
                    name, data = me.get(timeout=15)
                    self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
                except queue.Empty: self.wfile.write(b": still here\n\n")
                self.wfile.flush()
        except OSError: pass
        finally:
            with lock: streams.remove(me)
            self.close_connection = True

    def route(self, m, p, q, b, raw):
        get = m == "GET"
        if p == "/tickets": return self.list(q)
        if x := re.fullmatch(r"/tickets/([^/]+)(/.*)?", p):
            t = tickets.get(x[1])
            if t and get and not x[2] and q.get("mark_read") != "false": t["unread"] = False
            return self.ticket(m, t, x[2] or "", b, raw) if t else self.fail(404, "not_found")
        if x := re.fullmatch(r"/attachments/([^/]+)/content", p):
            f = files.get(x[1])
            return self.send(raw=f[0], ctype=f[1]) if f else self.fail(410, "gone")
        if x := re.fullmatch(r"/attachments/([^/]+)/notes", p):
            f = files.get(x[1])
            if m != "POST": return self.fail(405, "method_not_allowed")
            if not f: return self.fail(410, "gone")
            if b"\0" in f[0]: return self.fail(422, "not_a_log")
            if "--no-ai" in sys.argv: return self.fail(409, "ai_paused")
            lines = f[0].decode("utf8", "replace").split("\n")
            bad = [i for i, s in enumerate(lines) if "ERROR" in s or "Exception" in s or "Caused by" in s][:3]
            why = ["The first real error. The page it wants to draw was already closed.", "The same problem again, a moment later.", "I'm unsure about this one: it may only be a result of the first error."]
            return self.send(dict(notes=[dict(line=i + 1, reason=w) for i, w in zip(bad, why)], partial=len(lines) > 400, created_at=iso()))
        if p == "/me/languages":
            if not get: SPOKEN[:] = b["languages"]
            return self.send(dict(languages=SPOKEN))
        if p == "/feed": return self.send(dict(items=feed()))
        if p == "/me/status":
            if not get:
                for k in ("away_until", "away_note"):
                    if k in b: STATUS[k] = b[k]
                if "notify" in b: NOTIFY.update(b["notify"])
            return self.send(dict(user_id=ME, max_claims=10, claims=sum(t["assignee_id"] == ME and t["status"] == "open" for t in tickets.values()), notify=NOTIFY, push=dict(configured=True, public_key=None, subscriptions=1), **STATUS))
        if p == "/me/public-name":
            if not get: STATUS_NAME[0] = b.get("public_name")
            return self.send(dict(public_name=STATUS_NAME[0], account_name="Tester"))
        if p == "/staff": return self.send(STAFF)
        if p == "/projects": return self.send(PROJECTS)
        if p == "/macros":
            if not get:
                MACROS.append(dict(MACROS[0], id=uid(), uses=0, updated_at=iso(), actions={}, **{k: v for k, v in b.items() if k not in ("id",)}) if False else {**MACROS[0], **b, "id": uid(), "uses": 0, "updated_at": iso()})
                return self.send(MACROS[-1])
            return self.send(MACROS)
        if x := re.fullmatch(r"/macros/([^/]+)(/render)?", p):
            i = next((i for i, a in enumerate(MACROS) if a["id"] == x[1]), None)
            if i is None: return self.fail(404, "not_found")
            if x[2]: return self.send(dict(content=MACROS[i]["body"].replace("{{player}}", tickets[q["ticket_id"]]["contact_name"])))
            if m == "DELETE": MACROS.pop(i); return self.send(status=204)
            if not get: MACROS[i].update({k: v for k, v in b.items() if k != "reviewed"}); MACROS[i]["stale"] = False
            return self.send(MACROS[i])
        if p == "/rules":
            if not get: RULES.append({**RULES[0], **b, "id": uid(), "hits": 0, "accepted": 0}); return self.send(RULES[-1])
            return self.send(RULES)
        if x := p != "/rules/test" and re.fullmatch(r"/rules/([^/]+)", p):
            i = next((i for i, a in enumerate(RULES) if a["id"] == x[1]), None)
            if i is None: return self.fail(404, "not_found")
            if m == "DELETE": RULES.pop(i); return self.send(status=204)
            RULES[i].update(b); return self.send(RULES[i])
        if p == "/incidents":
            if not get:
                b.pop("ticket_ids", None)
                INCIDENTS.insert(0, {**INCIDENTS[0], "id": uid(), "status": "active", "created_at": iso(), "ticket_count": 0, "unresolved_count": 0, "unread_count": 0, "hourly": [], "outage": False, "show_banner": False, **b}); return self.send(INCIDENTS[0])
            return self.send(dict(items=[a for a in INCIDENTS if q.get("status") in (None, a["status"])], next=None))
        if x := re.fullmatch(r"/incidents/([^/]+)(/.*)?", p):
            a = next((a for a in INCIDENTS if a["id"] == x[1]), None)
            if not a: return self.fail(404, "not_found")
            if x[2] == "/fix": a.update(status="fixed", fix_message=b.get("fix_message"), fixed_in_version=b.get("version"), fixed_at=iso())
            elif not get and not x[2]: a.update(b)
            return self.send({**a, "tickets": list(tickets.values())[:4]})
        if p == "/issues": return self.send(dict(items=[a for a in ISSUES if q.get("state") in (None, a["state"])], next=None))
        if x := re.fullmatch(r"/issues/([^/]+)(/.*)?", p):
            a = next((a for a in ISSUES if a["id"] == x[1]), None)
            if not a: return self.fail(404, "not_found")
            if m == "DELETE" and not x[2]: ISSUES.remove(a); return self.send(status=204)
            if x[2] == "/file": a.update(state="open", number=240, url="https://github.com/Example/PolyPlus/issues/240", filed_at=iso())
            elif not get and "fields" in b: a["fields"] = b["fields"]; a["title"] = b["fields"]["title"]
            return self.send(a)
        if p == "/crashes": return self.send(dict(items=[c for c in CRASHES if q.get("issue") in (None, "ignored" if c["ignored_at"] else "linked" if c["issue"] else "none")], next_cursor=None, counts=dict(all=3, no_issue=2, linked=1, ignored=0)))
        if x := re.fullmatch(r"/crashes/([^/]+)(/.*)?", p):
            c = next((c for c in CRASHES if c["fingerprint"] == x[1]), None)
            if not c: return self.fail(404, "not_found")
            if x[2] == "/ignore": c["ignored_at"] = iso() if m == "PUT" else None
            return self.send(dict(item=c, newest_tickets=list(tickets.values())[:3]))
        if p == "/needs-you": return self.send([dict(id="n1", kind="fixed_version", issue_id=ISSUES[0]["id"], ticket_id=None, project_id="oneconfig", incident_id=None, asked_at=iso(-90), issue=ISSUES[0], suggested_version="1.4.32")])
        if p == "/reviews":
            for x in REVIEWS: x.update(number=tickets[x["ticket_id"]]["number"], subject=tickets[x["ticket_id"]]["subject"], category=tickets[x["ticket_id"]]["category"])
            out = [x for x in REVIEWS if (x["verdict"] is None) == (q.get("status", "open") == "open") and q.get("source") in (None, "", x["source"])]
            return self.send(dict(items=out, total=len(out), next_cursor=None, sampling=[]))
        if p.startswith("/reviews/"):
            x = next(x for x in REVIEWS if x["id"] == p.rsplit("/", 1)[1])
            x.update(verdict=b["verdict"], fix_note=b.get("fix_note"), reviewed_by=ME, reviewed_at=iso()); return self.send(dict(ok=True))
        if p == "/link-approvals": return self.send([a for x in extra.values() for a in x["link_approvals"] if a["status"] == "open"])
        if x := re.fullmatch(r"/link-approvals/([^/]+)", p):
            for y in extra.values():
                for a in y["link_approvals"]:
                    if a["id"] == x[1]: a["status"] = "denied" if b.get("decision") == "deny" else "approved"
            return self.send(dict(ok=True))
        if p == "/rules/test":
            hit = [t for t in tickets.values() if any(k in t["subject"].lower() for k in b["match"].get("keywords", []))]
            return self.send(dict(checked=75, with_log=3, matched=len(hit), staff_sent=1, missed=0, tickets=[dict(id=t["id"], number=t["number"], subject=t["subject"], category=t["category"], created_at=t["created_at"]) for t in hit[:10]], logs_read=3, logs_skipped=0, logs_unread=0, inconclusive=0, slow_logs=0, slowest_log_ms=None, slowest_ticket_number=None, timed_out=False))
        if p == "/agent/status": return self.send(dict(turns_this_hour=31, spend_today_usd=4.217, budget_today_usd=12.5, pacing_step=1, tickets_owned=5, waiting_on_support=2, other_owned=0, at_reply_cap_this_week=3, quality=dict(crash=dict(thumbs_down=0.04, flags=0.012, reopens=0.08, harmful=0), bug=None), key_pool=[dict(organization="Example one", key_ref="a", grant_day=3, empty_until=None), dict(organization="Example two", key_ref="b", grant_day=17, empty_until=iso(900))], pool_alerts={}, legal_check_confirmed=True))
        if p == "/kb/articles": return self.send(dict(fresh_since=iso(-100000), articles=ARTICLES))
        if p == "/release-notes": return self.send([dict(id=f"r{i}", project_id="oneconfig", version=f"1.4.3{1 - i}", released_at=iso(-9000 * (i + 1)), body="## Fixed\n\n- The menu no longer crashes when it's closed **twice**\n- Capes load faster", source_url=None, fetched_at=iso(-100)) for i in range(2)])
        if p == "/pointer/settings": return self.send(dict(mode="shadow", channels=[dict(kind="channel", id="1"), dict(kind="category", id="2")], skip_roles=["9"], staff_roles=["8"], log_bots=[], cooldown_hours=6))
        if p == "/discord/server": return self.send(dict(channels=[dict(id="1", name="help", kind="text", parent_id="2", everyone_can_view=True), dict(id="2", name="Community", kind="category", parent_id=None, everyone_can_view=True)], roles=[dict(id="8", name="Staff"), dict(id="9", name="Muted")]))
        if p == "/panel": return self.send(dict(channel_id="1", title="Need help?", fields=[dict(name="Before you ask", value="Look at the pinned messages first.")], footer="Example", emoji=None))
        if p.startswith("/test-builds/"):
            x = next(a for a in BUILDS if a["id"] == p.rsplit("/", 1)[1]); x.update(b); return self.send(x)
        if p == "/test-builds":
            for i, x in enumerate(BUILDS): x["ticket_id"] = list(tickets)[5 + i]
            return self.send([x for x in BUILDS if not q.get("outstanding") or not x["results"]])
        if p == "/test-builds": return self.send(dict(items=BUILDS, next=None))
        if p == "/stats": return self.send(dict(**{"from": iso(-43200), "to": iso()}, open_count=18, created=342, first_reply_secs=dict(median=1260, p90=14400), resolution_median_secs=50400, by_category=[dict(category=c, count=n) for c, n in [("crash", 120), ("bug", 82), ("how_to", 61), ("cosmetics_store", 44), ("other", 35)]], by_project=[dict(project_id=a["id"], name=a["name"], count=n) for a, n in zip(PROJECTS, (190, 96, 56))], by_resolution=[dict(resolution=r, count=n) for r, n in [("fixed", 150), ("answered", 88), ("no_reply", 40)]], rules=[], agent=dict(resolved_share=0.41, handoffs_by_reason=[dict(reason="requested_human", count=31), dict(reason="upset", count=9)], first_reply_secs=dict(median=48, p90=130), reopen_rate=0.06, thumbs_down_rate=0.03, flag_rate=0.02, cost_per_day=[dict(day=iso(-1440 * (13 - i))[:10], cost_usd=2 + (i * 7 % 5) * 0.8) for i in range(14)], cost_per_resolved=0.21, kb_gaps=7)))
        if p == "/agent/settings":
            if not get:
                for k, v in b.items():
                    if isinstance(v, dict): AGENT[k] = {a: c for a, c in {**AGENT.get(k, {}), **v}.items() if c is not None}
                    else: AGENT[k] = v
            return self.send(AGENT)
        if p == "/agent/kb-gaps": return self.send([dict(topic="Shaders", count=4, questions=[dict(ticket_id=None, number=510, question="Which shaders work with OneConfig?", created_at=iso(-600))])])
        if p == "/agent/incident-candidates": return self.send([dict(id="k1", summary="Three players can't log in to the launcher", ticket_ids=list(tickets)[:3], numbers=[500, 501, 502], created_at=iso(-30))])
        if p == "/settings/history": return self.send(dict(items=[dict(id=1, key="support.agent.mode", before="shadow", after="draft", actor_user_id=5, actor_name="Juniper", data=dict(reason="Ready to try drafts"), created_at=iso(-3000))], next=None))
        if x := re.fullmatch(r"/contacts/([^/]+)/(.*)", p): return self.send([] if x[2] == "exports" and get else dict(ok=True))
        if get: return self.fail(404, "", "")
        self.send(dict(ok=True))

    def list(self, q):
        own, st = q.get("ownership"), q.get("status", "").split(",") if q.get("status") else None
        out = []
        for t in tickets.values():
            if own == "mine" and (t["assignee_id"] != ME or t["ownership"] == "agent"): continue
            if own == "escalated" and not t["escalated_at"]: continue
            if own not in (None, "mine", "escalated") and t["ownership"] != own: continue
            if st and t["status"] not in st: continue
            if q.get("watching") and not extra[t["id"]]["watching"]: continue
            if q.get("category") and t["category"] != q["category"]: continue
            if q.get("source") and t["source"] != q["source"]: continue
            w = q.get("q", "").lower().lstrip("#")
            if w and w not in t["subject"].lower() and w not in t["contact_name"].lower() and w != str(t["number"]): continue
            out.append(t)
        # Newest ticket first, unless it's the ones without an owner or the escalated ones. Closed ones come along unless `status` says otherwise.
        by = "up_for_grabs_since" if own == "up_for_grabs" else "escalated_at" if q.get("sort") == "escalated" else None
        place = (lambda t: (t[by] or t["created_at"], t["number"])) if by else (lambda t: (-t["number"],))
        out.sort(key=place)
        if q.get("cursor"): out = [t for t in out if place(t) > (tuple([q["cursor"].split("_")[0], int(q["cursor"].split("_")[1])]) if by else (-int(q["cursor"]),))]
        more, out = len(out) > 50, out[:50]
        self.send(dict(items=out, next=(f"{place(out[-1])[0]}_{out[-1]['number']}" if by else str(out[-1]["number"])) if more else None, incident_hidden=0))

    def ticket(self, m, t, part, b, raw):
        x = extra[t["id"]]
        if m == "GET" and part == "": return self.send(detail(t))
        if part == "/suggestions":
            out = ([dict(rule_id=RULES[0]["id"], rule_name="Cape questions", macro_id=MACROS[2]["id"], macro_name="Cape not showing", content=MACROS[2]["body"], resolves=False, suggested_at=iso())] if "Cape" in t["subject"] else []) if t["number"] != 500 else ([dict(rule_id=RULES[0]["id"] + str(n), rule_name="x", macro_id=MACROS[n]["id"], macro_name=MACROS[n]["name"], content=MACROS[n]["body"], resolves=n == 1, suggested_at=iso()) for n in range(3)])
            return self.send([r for r in out if r["rule_id"] not in x.get("dismissed", [])])
        if part == "/translations":
            if m != "POST": return self.fail(405, "method_not_allowed")
            # The first call finds one of them, the next all, as if a model were working on it.
            asked_words[t["id"]] = asked_words.get(t["id"], 0) + 1
            known = dict(ABROAD)
            out = [dict(message_id=y["id"], source_language="ru" if "игра" in y["content"] else "es", content=known[y["content"]]) for y in x["messages"] if y["content"] in known and not y["internal"]]
            out = [o for o in out if o["source_language"] not in SPOKEN]
            first = asked_words[t["id"]] == 1 and len(out) > 1 and "--dump" not in sys.argv
            return self.send(dict(translations=out[:1] if first else out, pending=first))
        if part.startswith("/suggestions/"):
            x["dismissed"] = x.get("dismissed", []) + [part[13:]]
            return self.send(status=204)
        if part == "/images":
            if b"\r\n\r\n" not in raw or not raw.rstrip().endswith(b"--"): return self.fail(422, "wrong_type")
            i = uid(); images[i] = raw.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n--", 1)[0]
            print("  picture of", len(images[i]), "bytes, starts", images[i][:4], flush=True)
            return self.send(dict(id=i, file_name="picture.jpg", content_type="image/jpeg", size_bytes=len(images[i])))
        if part == "/messages":
            if "fail" in b["content"]: return self.fail(500, "server_error")
            to = b.get("reply_to_id")
            if to is not None:
                of = next((y for y in x["messages"] if y["id"] == to), None)
                if not isinstance(to, int) or not of or not b["internal"] and (of["internal"] or of["to_agent"] or of["deleted_at"]): return self.fail(422, "reply_target")
            claimed = t["ownership"] == "up_for_grabs" and not b["internal"] and not b.get("as_helper") and not b.get("triage")
            if t["ownership"] == "agent" and not b["internal"]: return self.fail(409, "agent_owner")
            if claimed: t.update(ownership="claimed", assignee_id=ME, assignee_name="Tester", owned_at=iso()); event(t, "claim", 0, ME)
            n = msg(t, "staff", b["content"], 0, "Tester", author_user_id=ME, internal=b["internal"], to_agent=bool(b.get("to_agent")), macro_id=b.get("macro_id"), reply_to_id=to)
            for i in b.get("image_ids", []): file(t, n, "picture.jpg", "screenshot", images[i], "image/jpeg")
            if not b["internal"]:
                t["owner_last_reply_at"] = iso(); t["status"] = "pending" if t["status"] == "open" else t["status"]
                if "ping" in b["content"]:
                    def later():
                        time.sleep(2)
                        with lock: msg(t, "contact", "pong, that worked!", 0, t["contact_name"]); t.update(status="open", unread=True, last_activity_at=iso())
                        tell("message", ticket_id=t["id"])
                    threading.Thread(target=later, daemon=True).start()
            tell("message", ticket_id=t["id"])
            return self.send(dict(message=n, attachments=[], claimed=claimed))
        if part == "/claim":
            if m == "DELETE": t.update(ownership="up_for_grabs", assignee_id=None, assignee_name=None, up_for_grabs_since=iso()); event(t, "release", 0, ME)
            elif t["number"] == 503: return self.send(dict(error="already_claimed", owner_name="Juniper"), 409)
            else: t.update(ownership="claimed", assignee_id=ME, assignee_name="Tester", owned_at=iso()); event(t, "claim", 0, ME)
        elif part == "/takeover": t.update(ownership="claimed", assignee_id=ME, assignee_name="Tester", owned_at=iso(), draft_ready=False, agent_typing=False); event(t, "takeover", 0, ME)
        elif part == "/hand-back": t.update(ownership="agent", assignee_id=None, assignee_name=None); event(t, "hand_back", 0, ME)
        elif part == "/agent-pause": t["agent_paused_until"] = None if m == "DELETE" else iso(30)
        elif part == "/watch": x["watching"] = m == "PUT"
        elif part == "/escalate": t["escalated_at"] = None if m == "DELETE" else iso(); event(t, "escalate", 0, ME, note=b.get("note"))
        elif part == "/requests":
            for k in b["kinds"]: x["requests"].append(dict(id=uid(), ticket_id=t["id"], kind=k, status="open", requested_by=ME, agent=False, attachment_id=None, spark_url=None, created_at=iso(), fulfilled_at=None))
        elif part.startswith("/requests/"): x["requests"] = [r for r in x["requests"] if r["id"] != part[10:]]
        elif part.startswith("/drafts/"):
            t["draft_ready"] = False
            for g in x["messages"]:
                if str(g["id"]) == part.split("/")[2]: g.update(draft_state="sent", internal=False)
        elif part.startswith("/messages/"):
            for g in x["messages"]:
                if str(g["id"]) == part.split("/")[2]:
                    if m == "DELETE": g["deleted_at"] = iso()
                    else: g.update(content=b["content"], edited_at=iso())
        elif part == "/split":
            n = make(len(tickets), "claimed", age=1, assignee=ME); n["subject"] = b.get("subject") or "Moved messages"
            tell("ticket_created", ticket_id=n["id"]); return self.send(n)
        elif part == "" and b.get("resolution") == "bug_filed" and any(q["state"] == "open" for q in x["issues"]):
            event(t, "status", 0, ME, **{"from": t["status"], "to": "on_hold", "reason": "waiting_fix"}); t["status"] = "on_hold"
        elif part == "":
            for k, v in b.items():
                if k == "assignee_id": t.update(ownership="claimed" if v == ME else "assigned", assignee_id=v, assignee_name=next(s["name"] for s in STAFF if s["id"] == v)); event(t, "assign", 0, ME, to=v)
                elif k == "snoozed_until": t[k] = v; t["status"] = "on_hold" if v else "open"; event(t, "snooze", 0, ME, action="set" if v else "ended", until=v, release=None)
                elif k != "expected": event(t, k, 0, ME, **{"from": t.get(k), "to": v}); t[k] = v
        tell("ticket_updated", ticket_id=t["id"])
        self.send(t)


STATUS_NAME = ["Tester"]
WAIT = int(sys.argv[sys.argv.index("--sign-in") + 1]) if "--sign-in" in sys.argv else 0
SLOW = int(sys.argv[sys.argv.index("--slow") + 1]) if "--slow" in sys.argv else 0


def steps():
    """The ticket Frost is on says what it does, over and over."""
    words = ["Reading the log", "Looking for this crash in known issues", "Checking which version has the fix", "Writing the reply"]
    i = 0
    while True:
        time.sleep(4)
        t = next((t for t in tickets.values() if t["agent_typing"]), None)
        if t: tell("agent_progress", ticket_id=t["id"], text=words[i % 4])
        i += 1


def dump(port, name):
    """Writes what the backend answers to a file, for the tests: addresses without their queries."""
    import urllib.request
    out = {}
    def get(path, full=None, how="GET"):
        r = urllib.request.Request(f"http://127.0.0.1:{port}{full or '/v1/admin/support' + path}", headers={"Authorization": "Bearer mock"}, method=how)
        try: raw = urllib.request.urlopen(r).read()
        except Exception as e: print(path, e); return None
        out[path] = raw.decode("utf8", "replace") if raw[:4] != b"\x89PNG" and b"ftyp" not in raw[:12] else ""
        try: return json.loads(raw)
        except ValueError: return None
    get("/v1/me", "/v1/me"); get("/v1/oauth/grants", "/v1/oauth/grants")
    for p in ["/me/status", "/me/notifications", "/me/public-name", "/me/languages", "/feed", "/staff", "/projects", "/macros", "/rules", "/stats", "/incidents", "/crashes", "/issues", "/needs-you", "/test-builds",
              "/reviews", "/agent/incident-candidates", "/agent/kb-gaps", "/link-approvals", "/agent/settings", "/agent/status", "/settings/history", "/kb/articles", "/release-notes", "/pointer/settings", "/discord/server", "/panel"]: get(p)
    # The first tickets are the ones with something of everything in them.
    get("/tickets", "/v1/admin/support/tickets?cursor=525")
    for i, t in enumerate(list(tickets.values())[:18]):
        x = get("/tickets/" + t["id"]); get("/tickets/" + t["id"] + "/suggestions"); get("/tickets/" + t["id"] + "/translations", how="POST")
        for f in extra[t["id"]]["attachments"]:
            get(f"/attachments/{f['id']}/content")
            if f["kind"] in ("log", "crash_report"): get(f"/attachments/{f['id']}/notes", how="POST")
    for i in INCIDENTS: get("/incidents/" + i["id"])
    for c in json.loads(out.get("/crashes", "{}")).get("items", []): get("/crashes/" + c["fingerprint"])
    for k in [k for k in out if k.endswith("/content") and len(out[k]) > 9000]: out[k] = out[k][:3000] + out[k][-3000:]
    with open(name.replace("answers.json", "example.sparkprofile"), "wb") as f: f.write(SPARK)
    with open(name, "w") as f: json.dump(out, f, ensure_ascii=False)
    print(len(out), "answers")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8931
    threading.Thread(target=steps, daemon=True).start()
    ThreadingHTTPServer.daemon_threads = True
    print(f"http://127.0.0.1:{port}", flush=True)
    server = ThreadingHTTPServer(("127.0.0.1", port), H)
    if "--dump" in sys.argv:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        dump(port, sys.argv[sys.argv.index("--dump") + 1])
    else: server.serve_forever()
