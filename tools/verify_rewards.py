"""Mesen checks of Phase 9 upgrades, real contact damage, menu and boss clear.
Four bosses (user, 2026-10-30): Bright/Ring/Dust/Dive are cut (always beaten, not
selectable), so the cases use Pharaoh Man (stage 3, $A9 bit $08: capsule + missile
pack, contact damage 4). Reward_Reconcile adds the cut bits $71 to any mask."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import mesen
from mesen import Run

fails = 0
STATE = (0xB0, 0x6071, 0x6072, 0x6073, 0x6074, 0x6075, 0x6076, 0x6005, 0x6006)
ROM = open("build/mm4quote.nes", "rb").read()[16:]
SYM = {m[2]: int(m[1], 16) for m in re.finditer(r"base \$([0-9a-f]+); ([\w.]+):", open("build/mm4quote.sym").read())}


def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    fails += not ok


# Fixture only: position Quote at the live Pharaoh Man object's collision box.
# Actual collision, protection, HP, EXP and hurt-state code all run normally.
mesen.LUA_HEAD = mesen.LUA_HEAD.replace('elseif s[1] == "write" then', r'''
    elseif s[1] == "overlapBoss" then
      local found = false
      for k = 8, 23 do
        if rd(0x300+k) == 0x84 then
          emu.write(0x330, rd(0x330+k), emu.memType.nesDebug)
          emu.write(0x348, rd(0x348+k), emu.memType.nesDebug)
          emu.write(0x378, rd(0x378+k), emu.memType.nesDebug)
          found = true
          break
        end
      end
      if not found then print("TIMEOUT boss contact fixture"); emu.stop(3); return end
      i = i + 1
    elseif s[1] == "weakenBoss" then
      local k = rd(0x146)
      emu.write(0x450+k, 1, emu.memType.nesDebug)
      emu.write(0x5B8+k, 0, emu.memType.nesDebug)
      i = i + 1
    elseif s[1] == "pickupFixture" then
      local k = 23
      local wr = function(a,v) emu.write(a,v,emu.memType.nesDebug) end
      -- $9B is Explosion_DropRoll's native type; it retains that type as a pickup.
      wr(0x300+k, 0x9B); wr(0x558+k,s[2]); wr(0x588+k,0xC3); wr(0x5A0+k,0xBB)
      wr(0x408+k,0); wr(0x468+k,0x0A); wr(0x480+k,0xFF)
      wr(0x528+k,0x80); wr(0x540+k,0); wr(0x570+k,8)
      wr(0x330+k,(rd(0x330)+s[3]) & 255); wr(0x348+k,rd(0x348))
      wr(0x378+k,rd(0x378)-8); wr(0x390+k,rd(0x390))
      wr(0x3D8+k,0); wr(0x3F0+k,0)
      i = i + 1
    elseif s[1] == "crystalFixture" then
      local k = 22
      local wr = function(a,v) emu.write(a,v,emu.memType.nesDebug) end
      wr(0x300+k,2); wr(0x558+k,0x4A); wr(0x5A0+k,0)
      wr(0x408+k,0); wr(0x468+k,0); wr(0x498+k,0); wr(0x480+k,0xFF)
      wr(0x4F8+k,1); wr(0x528+k,0x80); wr(0x330+k,rd(0x330)); wr(0x348+k,rd(0x348))
      wr(0x378+k,rd(0x378)); wr(0x390+k,rd(0x390)); wr(0x3D8+k,0x80); wr(0x3F0+k,1)
      i = i + 1
    elseif s[1] == "resetFixture" then
      i = i + 1
      emu.reset()
      return
    elseif s[1] == "write" then''')


def result(r, name):
    res = r.go()
    check(name + ": script completed", res.code == 0 and not res.timeout, res.timeout or res.code)
    return res


def stage(mask=0):
    return Run().start_stage("pharaoh").write(0xA9, mask).wait(3)


def verify_menu():
    # Reconcile actual running state, draw both new passive items and reserve HUD.
    r = stage(255).read("all", *STATE).snap("reserve-stars")
    r.read("oam", *range(0x200, 0x300))
    r.write(0xA0, 6).wait(15).tap("start", after=80).snap("items")
    r.chr("ammo", 0x400 + 8 * 32 + 13, 0x400 + 8 * 32 + 19, "nesNametableRam")
    # Item column wraps after six; down from the terminal should select the Star.
    r.tap("down", after=12).tap("down", after=12).read("starCursor", 0x5F2)
    r.snap("star-selected").tap("start", after=150).read("afterPassive", 0xA0)
    res = result(r, "all upgrades and passive menu")
    v = res.reads.get("all", [])
    check("all bosses yield 16 reserve, 20 missiles and both passives", len(v) == 9 and v[1:7] == [255, 16, 16, 3, 20, 3], v)
    oam = res.reads.get("oam", [])
    check("reserve HUD row uses at most six sprites", len(oam) == 256 and 0 < sum(oam[i] == 48 for i in range(0, 256, 4)) <= 6)
    off = 0x47 * 0x2000
    digits = ROM[off + (SYM["Menu_Digits"] & 8191):][:10]
    blank = ROM[off + (SYM["Menu_Blank"] & 8191)]
    slash = ROM[off + (SYM["Menu_Slash"] & 8191)]
    check("missile menu displays the expanded maximum: 10/20", res.chr.get("ammo") == bytes([blank,digits[1],digits[0],slash,digits[2],digits[0],blank]), list(res.chr.get("ammo", b"")))
    check("down from the terminal selects the second-row Whimsical Star", res.reads.get("starCursor") == [0x16], res.reads.get("starCursor"))
    check("selecting a passive closes the menu without changing the equipped weapon", res.reads.get("afterPassive") == [6], res.reads.get("afterPassive"))
    res.save_grid("build/shots/rewards_menu.png", cols=2)



def verify_tank():
    # Spend a tank when base HP is full but the reserve is empty. Repeat when full.
    r = stage(8).write(0x6073, 0).write(0xA2, 2).tap("start", after=80)
    r.tap("down", after=12).tap("start", after=240).read("refilled", 0xB0, 0x6073, 0xA2)
    # MM4 stays in the menu after refill, with its cursor back on the first arm.
    r.tap("down", after=12).tap("start", after=80).read("stillFull", 0xA2, 0x5F2)
    res = result(r, "E-tank reserve refill")
    check("E-tank at full base HP fills reserve and spends one tank", res.reads.get("refilled") == [0x9C, 4, 1], res.reads.get("refilled"))
    check("attempting another E-tank while full keeps the tank and menu selection", res.reads.get("stillFull") == [1, 0x10], res.reads.get("stillFull"))



def verify_contact():
    # Pharaoh Man contact damage is 4. Give no artificial invulnerability or damage
    # modification; move Quote onto his live object once per frame until hurt.
    for mask, reserve, stars, hp, exp, left in ((0, 0, 0, 24, 6, 0), (8, 4, 0, 28, 6, 0),
                                               (128, 0, 0, 24, 8, 0), (4, 0, 3, 28, 10, 2)):
        r = Run().goto_boss("pharaoh").write(0xA9, mask).wait(3)
        for a, value in ((0xB0, 0x9C), (0x6073, reserve), (0x6076, stars), (0x6005, 2),
                         (0x6030, 2), (0x6006, 10), (0x6040, 10), (0x3C, 0)):
            r.write(a, value)
        for _ in range(8):
            r.steps.append('{"overlapBoss"}')
            r.wait(1)
        r.read("hit", *STATE).snap(f"contact-{mask:02x}")
        res = result(r, f"contact mask {mask:02x}")
        v = res.reads.get("hit", [])
        check(f"contact mask {mask:02x}: HP {hp}, EXP {exp}, stars {left}",
              len(v) == 9 and (v[0] & 31, v[8], v[6]) == (hp, exp, left), v)
        res.save_grid(f"build/shots/rewards_contact_{mask:02x}.png", cols=1)



def verify_clear():
    # Defeat Pharaoh Man in his actual boss room; the existing clear sequence must
    # award the capsule and missile pack, show both names and return to stage select.
    r = Run().goto_boss("pharaoh")
    r.steps.append('{"weakenBoss"}')
    for f in range(600):                # jump and fire: he stands on the raised floor
        r.write(0xB0, 0x9C)
        r.hold(1, *(["a"] if f % 40 < 16 else []) + (["b"] if f % 6 < 2 else []))
    r.until(0xA9, 0x79, limit=1800, what="Pharaoh Man clear").wait(520)
    r.read("reward", 0xA9, 0x6072, 0x6073, 0x6075).snap("life-capsule-reward")
    r.chr("rewardChr", 0x1000, 0x1FFF)
    r.read("rewardOam", *range(0x200, 0x300)).read("rewardPalette", 0x611, 0x612, 0x613)
    r.wait(800).read("progress", 0xA9, 0x6072, 0x6075)
    r.snap("before-stage-selection")
    r.tap("start",after=180).snap("stage-selection")
    # Leave Pharaoh's square for Toad's (below) and pick it, so this exercises the
    # actual stage-pick save.
    r.tap("down",after=12).tap("start",after=400)
    r.read("saved",0x6010,0x6013,0x6080,0x6081)
    r.write(0xA9,0).write(0x6073,0)
    r.steps.append('{"resetFixture"}')
    r.wait(840).tap("start",after=90).tap("down",after=12).tap("down",after=12).snap("continue-choice")
    r.tap("start",after=180).read("continued",0xA9,0x6072,0x6073,0x6075)
    res = result(r, "real boss clear and reward screen")
    expected_chr = ROM[0x4A * 8192:0x4A * 8192 + 4096]
    check("reward screen loads isolated Quote portrait tiles", res.chr.get("rewardChr") == expected_chr)
    oam = res.reads.get("rewardOam", [])
    pieces = [(oam[i], oam[i + 1], oam[i + 2], oam[i + 3])
              for i in range(0, len(oam), 4) if oam[i] < 240]
    check("reward portrait renders without exceeding eight sprites on any scanline",
          bool(pieces) and all(sum(y <= scan < y + 8 for y, t, a, x in pieces) <= 8 for scan in range(240)))
    check("reward portrait keeps Quote's red and white palette", res.reads.get("rewardPalette") == [15,48,22], res.reads.get("rewardPalette"))
    check("Pharaoh Man grants a +4 capsule and a +5 missile pack", res.reads.get("reward") == [0x79, 4, 4, 15], res.reads.get("reward"))
    check("reward sequence preserves progress and does not duplicate upgrades", res.reads.get("progress") == [0x79, 4, 15], res.reads.get("progress"))
    check("stage selection auto-saves the earned rewards",res.reads.get("saved")==[1,0x79,0xD9,4],res.reads.get("saved"))
    check("reset and title CONTINUE restore the earned rewards",res.reads.get("continued")==[0x79,4,4,15],res.reads.get("continued"))
    res.save_grid("build/shots/rewards_boss_clear.png", cols=1)


def verify_pickups():
    r = stage(255).write(0xB0, 0x9B).write(0x6073, 0).write(0x6076, 0)
    r.steps.append('{"pickupFixture",26,0}')
    r.wait(4).read("health", 0xB0, 0x6073)
    for a, v in ((0x6005,2),(0x6030,2),(0x6006,9),(0x6040,9)):
        r.write(a,v)
    r.steps.append('{"crystalFixture"}')
    r.wait(4).read("star",0x6006,0x6076)
    r.write(0xA2,2)
    r.steps.append('{"pickupFixture",31,32}')
    r.wait(2).read("terminalOam",*range(0x200,0x300)).snap("terminal-in-stage")
    r.hold(40,"right").read("tank",0xA2)
    res = result(r,"world pickups and star recharge")
    check("real large health pickup fills base then nine reserve HP",res.reads.get("health")==[0x9C,9],res.reads.get("health"))
    check("real EXP crystal at full Lv3 restores a star",res.reads.get("star")==[10,1],res.reads.get("star"))
    o = res.reads.get("terminalOam",[])
    check("world E-tank draws all four terminal tiles",{0x8F,0x83,0x8E,0x84}.issubset(set(o[1::4])))
    check("world terminal still collects as an E-tank",res.reads.get("tank")==[3],res.reads.get("tank"))
    res.save_grid("build/shots/rewards_pickups.png",cols=1)


def verify_death():
    r = Run().goto_boss("pharaoh").write(0xA9,8).wait(3)
    r.write(0xB0,0x81).write(0x6073,2).write(0x3C,0)
    for _ in range(8):
        r.steps.append('{"overlapBoss"}')
        r.wait(1)
    r.read("dead",0x30,0x6073).wait(700).read("respawn",0xB0,0x6072,0x6073,0x6075).snap("respawn")
    res = result(r,"reserve fatal hit and respawn")
    check("a fatal hit exhausts reserve and enters MM4's death state",res.reads.get("dead")==[7,0],res.reads.get("dead"))
    check("respawn restores base and earned reserve capacity",res.reads.get("respawn")==[0x9C,4,4,15],res.reads.get("respawn"))
    res.save_grid("build/shots/rewards_respawn.png",cols=1)


CASES = {"menu": verify_menu, "tank": verify_tank, "contact": verify_contact, "clear": verify_clear, "pickups": verify_pickups, "death": verify_death}
for name in (sys.argv[1:] or CASES):
    CASES[name]()

print("all passed" if not fails else f"{fails} FAILED", flush=True)
sys.exit(bool(fails))
