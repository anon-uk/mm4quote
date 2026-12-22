"""Mesen: a register song (Strike the Earth!, hack/register_song.asm) in the real game. python3 -I tools/verify_register_song.py
At every frame the sound chip's registers are compared with the song's registers in the player's RAM (that these are the
song's own is tools/test_register_song.py's job), for every channel that no sound effect is using. Shovel Knight's stage: standing, running
and shooting, the pause menu, the boss's song, a death and the song starting again."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesen import Run
ROM = os.environ.get("ROM", "build/mm4quote.nes"); bad = 0
def check(ok, what):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", what, flush=True)
LUA = r'''local A, N, last = {}, emu.memType.nesDebug, ""
for i = 0, 24 do A[i] = 0 end
emu.addMemoryCallback(function(a, v) A[a - 0x4000] = v end, emu.callbackType.write, 0x4000, 0x4015)
emu.addEventCallback(function()
  local r = function(a) return emu.read(a, N) end
  if r(0x22) ~= 2 then return end
  local s = "off"
  if r(0x7000) == 1 and r(0x60E9) == 2 then
    if r(0xC0) & 2 > 0 then s = "paused " .. ((A[0] & 15) + (A[4] & 15) + (A[12] & 15) + (A[8] & 127) + (A[21] & 16))
    elseif r(0x7001) == 1 or r(0xCD) ~= 0 then s = "skip"
    else local f = r(0xCF); s = "on" .. (f & 15) .. " "
      local R = function(k, c) return r(0x7026 + 5 * k + c) end
      if f & 1 == 0 and (A[0] ~= R(0,0) or A[2] ~= R(1,0) or A[3] ~= R(2,0)) then s = s .. "1" end
      if f & 2 == 0 and (A[4] ~= R(0,1) or A[6] ~= R(1,1) or A[7] ~= R(2,1)) then s = s .. "2" end
      if f & 4 == 0 and (A[8] ~= R(0,2) or A[10] ~= R(1,2) or A[11] & 7 ~= R(2,2)) then s = s .. "T" end
      if f & 8 == 0 and (A[12] ~= R(0,3) or A[14] ~= R(1,3)) then s = s .. "N" end
      if (A[21] & 16 > 0) ~= (R(0,4) > 0) then s = s .. "B" end
    end
  elseif r(0x60E9) == 0 then s = "off " .. ((A[0] & 15) + (A[4] & 15) + (A[12] & 15) + (A[8] & 127) + (A[21] & 16)) .. " " .. r(0xCF) .. " " .. (r(0x753) | r(0x757)) end
  print("RS " .. wframe .. " " .. s)
end, emu.eventType.nmi)'''
def rows(z): return [(int(l.split(" ")[1]), l.split(" ", 2)[2]) for l in z.log.splitlines() if l.startswith("RS ")]
def summary(name, R, least):
    on = [(f, s) for f, s in R if s.startswith("on")]; wrong = [(f, s) for f, s in on if s.split(" ")[1]]; sfx = sum(not s.startswith("on0") for _, s in on)
    check(len(on) >= least and not wrong, f"{name}: {len(on)} frames ({sfx} with a sound effect), every free channel as the song has it" + (f"; {len(wrong)} wrong, first {wrong[:4]}" if wrong else ""))

r = Run(ROM); r.prefix.append(LUA); r.start_stage("drill")
for i in range(4): r.wait(100).write(0xB0, 0x9C)
for i in range(12): r.hold(20, "right", "a", "b").hold(12, "right").hold(4, "b").hold(12, "right").write(0xB0, 0x9C)
r.tap("start", after=100).tap("start", after=120)
for i in range(3): r.wait(60).hold(4, "b").write(0xB0, 0x9C)
r.read("menu", 0x30); z = r.go(timeout=80); R = rows(z); check(not z.timeout, "stage played, menu opened and closed"); summary("standing, running, shooting, menu", R, 1200)

r = Run(ROM); r.prefix.append(LUA); r.start_stage("drill").wait(200)
r.write(0x378, 0xF0).write(0x390, 1)
for i in range(16): r.wait(60)
z = r.go(timeout=80); R = rows(z); g = [(a[1].split(" ")[0][:3], a[0]) for a, b in zip(R, [(0, "")] + R) if a[1].split(" ")[0][:3] != b[1].split(" ")[0][:3]]
print("     state changes:", g[:14]); summary("a death", R, 400)
off = [s.split(" ") for f, s in R if s.startswith("off ")]; quiet = [s for s in off if s[2] == "0" and s[3] == "0"]
check(sum(s[1] != "0" for s in quiet) <= 2 and len(quiet) > 20, f"silent between the songs ({len(quiet)} frames without a song or an effect)")
st = [s[:2] for s, _ in g]; check(st[-1] == "on" and "of" in st[1:], "the song starts again after it")

r = Run(ROM); r.prefix.append(LUA); r.goto_boss("drill").wait(200).read("s", 0x7000, 0x60B3, 0x60E9); z = r.go(timeout=80)
check(not z.timeout and z.reads["s"][0] == 0 and z.reads["s"][1] == 6, f"Shovel Knight's fight: the boss song has the driver ({z.reads.get('s')})"); summary("before the fight", rows(z), 100)
print("all passed" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
