"""DOOM NES v12.0 — Complete Cycle-Accurate Mesen 2.1.1 Verification Suite:
  1) HBlank $5130 zone-switch dot accuracy check (must land between dots 257 and 319!)
  2) 12-goal scripted free-roam walk through E1M1 Hangar -> Nukage Vat -> Passage -> Computer Room
     (checks VBlank end scanline, Line-176 ExRAM copy end scanline, frames/view, + 16-shot contact sheet!)
  3) Live combat test (shooting 1993 DOOM Imps, kills, muzzle flash, Z-buffer hiding, + contact sheet!)
"""
import os, sys, pickle, re, subprocess
from PIL import Image

R = 'D:/RetroGameIdeas/nes_doom_v12'
ROM = f'{R}/doom_v12_mmc5.nes'
M = 'D:/RetroGameIdeas/tools/Mesen/Mesen.exe'
sym = pickle.load(open(f'{R}/out/sym.pkl', 'rb'))
sym['IRQX'] = sym.get('irq__x', 0)


def run_split_test():
    print('=== [1/3] MMC5 $5130 HBlank Zone-Switch Dot Timing Check ===')
    P = f'{R}/out/run_split'
    os.makedirs(P, exist_ok=True)
    lua = r'''local f,lo,hi=0,999,0 local log=io.open("%s/log.txt","w") local S={}
emu.addEventCallback(function()
  local ontitle = emu.read(%d, emu.memType.nesDebug)
  if ontitle == 1 then emu.setInput({start=(f%%20)>10},0); return end
  local k=(f//40)%%4
  emu.setInput({up=k<2,right=k==1,left=k==3,a=f%%30<4},0)
  emu.write(%d,100,emu.memType.nesDebug)
end,emu.eventType.inputPolled)
emu.addMemoryCallback(function(a,v)
  local z=emu.getState()
  local l,d=z["ppu.scanline"],z["ppu.cycle"]
  if f>60 and l>20 and l<150 and v>1 then
    S[l]=(S[l] or 0)+1
    if d<lo then lo=d end
    if d>hi then hi=d end
  end
end,emu.callbackType.write,0x5130)
emu.addEventCallback(function()
  f=f+1
  if f==900 then
    for l,n in pairs(S) do log:write("line "..l.." x"..n.."\n") end
    log:write("dots "..lo.." to "..hi.."\n")
    log:close()
    emu.stop(0)
  end
end,emu.eventType.endFrame)''' % (P, sym['ontitle'], sym['hp'])
    open(f'{P}/t.lua', 'w').write(lua)
    subprocess.run([M, '--testrunner', ROM, f'{P}/t.lua', '--timeout=60'], timeout=80)
    print(open(f'{P}/log.txt').read().strip())


def run_walk_test():
    print('\n=== [2/3] 12-Goal Free-Roam Walk, VBlank/IRQ Timing & Visual Sheet ===')
    P = f'{R}/out/run_walk'
    os.makedirs(P, exist_ok=True)
    for x in os.listdir(P):
        if x.endswith('.png'):
            os.remove(f'{P}/{x}')
    # Exact 668-cell BFS tour across EVERY SINGLE ICONIC 1993 E1M1 ROOM (INCLUDING ALL THE WAY UP THE FIXED ARMOR STAIRCASE!):
    # Start(21,19) -> Blue Carpet(21,25) -> Up Curved Armor Stairs(14,25)->(10,25) -> WEST GREEN ARMOR ROOM(4,25)!
    # -> Down Stairs(14,25)->(21,25) -> Computer Room(25,30)->(25,33) -> Outdoor SKY1 Courtyard(26,35)->(32,37)
    # -> Back to Main Hall(25,26) -> Zig-Zag Nukage Bridge(29,26)->(35,27)->(39,29) -> Exit Antechamber(51,6)!
    GOALS = [(21, 25), (14, 25), (10, 25), (4, 25), (14, 25), (21, 25),
             (25, 26), (25, 30), (25, 33), (26, 35), (32, 37), (25, 30),
             (25, 26), (35, 27), (39, 29), (51, 6)]
    shots = [20] + list(range(110, 2360, 150))
    lua = r'''local f,g,mt=0,1,emu.memType.nesDebug local inp={} local st={nmi=0,irq=0,steps=0} local log=io.open("@P/log.txt","w")
local function rd(a) return emu.read(a,mt) end
local G={@G} local shots={@S}
local function line() local z=emu.getState() return z["ppu.scanline"] or -99 end
emu.addEventCallback(function() emu.setInput(rd($ontitle)==1 and {start=f%20>10} or inp,0) end, emu.eventType.inputPolled)
emu.addMemoryCallback(function() if rd($ontitle)==1 then return end local l=line() if l<241 then l=l+262 end if l>st.nmi then st.nmi=l log:write("f"..f.." vblank work ends line "..l.."\n") end end, emu.callbackType.exec, $nmiend)
emu.addMemoryCallback(function() if rd($ontitle)==1 then return end local l=line() if l>st.irq then st.irq=l log:write("f"..f.." colour copy ends line "..l.."\n") end end, emu.callbackType.exec, @IRQX)
emu.addEventCallback(function() f=f+1 inp={}
 if rd($ontitle)==0 then emu.write($hp,100,mt) end
 local x,y=rd($xh)+rd($xl)/256,rd($yh)+rd($yl)/256 local ang=rd($angh)*256+rd($angl)
 if rd($ontitle)==0 and f>80 and G[g] then
   local dx,dy=G[g][1]-x,G[g][2]-y
   if math.abs(dx)+math.abs(dy)<1.3 then
     log:write("f"..f.." reached goal "..g.." at "..string.format("%.1f,%.1f",x,y).." steps "..rd($steps).."\n")
     g=g+1
   else
     local want=(-math.atan(dy,dx)/(2*math.pi)*1024)%1024
     local d=(want-ang+512)%1024-512
     if d>14 then inp.right=true elseif d<-14 then inp.left=true end
     if math.abs(d)<150 then inp.up=true end
   end
 elseif rd($ontitle)==0 and not G[g] then
   st.e=(st.e or f)
   if f-st.e<60 then inp.b=true inp.right=true elseif f-st.e<120 then inp.down=true end
 end
 if rd($ontitle)==0 and rd($steps)~=st.s then
   if st.sf and f-st.sf<20 and (inp.up or inp.down) then st.n=(st.n or 0)+1 st.t=(st.t or 0)+f-st.sf end
   st.s=rd($steps) st.sf=f
 end
 if shots[f] then local h=io.open(string.format("@P/%05d.png",f),"wb") h:write(emu.takeScreenshot()) h:close() end
 if f>=2400 then
   log:write("goals reached: "..(g-1).."/16 | frames per view: "..string.format("%.2f",(st.t or 0)/math.max(1,st.n or 0)).." over "..(st.n or 0).." views\n")
   log:close() emu.stop(0)
 end
end, emu.eventType.endFrame)'''
    lua = lua.replace('@P', P).replace('@G', ','.join('{%d,%d}' % q for q in GOALS))
    lua = lua.replace('@S', ','.join(f'[{s}]=true' for s in shots)).replace('@IRQX', str(sym['IRQX']))
    lua = re.sub(r'\$(\w+)', lambda m: str(sym[m[1]]), lua)
    open(f'{P}/t.lua', 'w').write(lua)
    subprocess.run([M, '--testrunner', ROM, f'{P}/t.lua', '--timeout=90'], timeout=110)
    print(open(f'{P}/log.txt').read().strip())
    fs = sorted(x for x in os.listdir(P) if x.endswith('.png'))
    im = [Image.open(f'{P}/{x}').convert('RGB') for x in fs]
    if im:
        w, h = im[0].size
        S = Image.new('RGB', (4 * w, -(-len(im) // 4) * h))
        for i, q in enumerate(im):
            S.paste(q, (i % 4 * w, i // 4 * h))
        S.resize((S.width * 3 // 2, S.height * 3 // 2), 0).save(f'{R}/out/walk_v12.png')
        print(f'Saved contact sheet -> {R}/out/walk_v12.png ({len(im)} shots)')


def run_combat_test():
    print('\n=== [3/3] Live Imp Combat Bot & Shotgun Verification ===')
    P = f'{R}/out/run_combat'
    os.makedirs(P, exist_ok=True)
    for x in os.listdir(P):
        if x.endswith('.png'):
            os.remove(f'{P}/{x}')
    shots = list(range(140, 1200, 90))
    lua = r'''local f,mt=0,emu.memType.nesDebug local inp={} local log=io.open("@P/log.txt","w")
local function rd(a) return emu.read(a,mt) end
local shots={@S}
emu.addEventCallback(function() emu.setInput(rd($ontitle)==1 and {start=f%20>10} or inp,0) end, emu.eventType.inputPolled)
emu.addEventCallback(function() f=f+1 inp={}
 if rd($ontitle)==0 then
   emu.write($hp,100,mt)
   -- Aim toward nearest living Imp (entities 0..5) and blast it with the Dark Gunmetal Shotgun!
   local bx,by,bd=nil,nil,999
   local px,py=rd($xh)+rd($xl)/256, rd($yh)+rd($yl)/256
   local ang=rd($angh)*256+rd($angl)
   for i=0,5 do
     local st=rd($est+i)
     if st>=1 and st<=4 then
       local ex,ey=rd($exh+i)+rd($exl+i)/256, rd($eyh+i)+rd($eyl+i)/256
       local dist=math.abs(ex-px)+math.abs(ey-py)
       if dist<bd then bd=dist; bx=ex; by=ey end
     end
   end
   if bx then
     local want=(-math.atan(by-py,bx-px)/(2*math.pi)*1024)%1024
     local d=(want-ang+512)%1024-512
     if d>18 then inp.right=true elseif d<-18 then inp.left=true end
     if math.abs(d)<90 and bd>2.8 then inp.up=true end
     if math.abs(d)<48 and bd<9.0 and (f%14)<3 then inp.a=true end
   end
 end
 if shots[f] then local h=io.open(string.format("@P/%05d.png",f),"wb") h:write(emu.takeScreenshot()) h:close() end
 if f>=1220 then
   log:write(string.format("combat done: kills=%d ammo=%d hp=%d\n", rd($kills), rd($ammo), rd($hp)))
   log:close() emu.stop(0)
 end
end, emu.eventType.endFrame)'''
    lua = lua.replace('@P', P).replace('@S', ','.join(f'[{s}]=true' for s in shots))
    lua = re.sub(r'\$(\w+)', lambda m: str(sym[m[1]]), lua)
    open(f'{P}/t.lua', 'w').write(lua)
    subprocess.run([M, '--testrunner', ROM, f'{P}/t.lua', '--timeout=90'], timeout=110)
    print(open(f'{P}/log.txt').read().strip())
    fs = sorted(x for x in os.listdir(P) if x.endswith('.png'))
    im = [Image.open(f'{P}/{x}').convert('RGB') for x in fs]
    if im:
        w, h = im[0].size
        S = Image.new('RGB', (4 * w, -(-len(im) // 4) * h))
        for i, q in enumerate(im):
            S.paste(q, (i % 4 * w, i // 4 * h))
        S.resize((S.width * 3 // 2, S.height * 3 // 2), 0).save(f'{R}/out/combat_v12.png')
        print(f'Saved combat sheet -> {R}/out/combat_v12.png ({len(im)} shots)')


if __name__ == '__main__':
    run_split_test()
    run_walk_test()
    run_combat_test()
