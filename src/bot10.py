"""python bot10.py NAME FRAMES skill(0 good, 1 sloppy) [shots,...]  plays doom_v10.nes in Mesen"""
import sys, os, pickle, re, subprocess
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(D, '..')); sys.path.insert(0, D)
from routes import *
BD = R + '/' + os.environ.get('DOOM_BUILD', 'build')
name, frames, skill = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); shots = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else list(range(330, frames, max(1, (frames - 330) // 15)))
sym = pickle.load(open(BD + '/sym.pkl', 'rb')); T = BD + '/run_' + name; os.makedirs(T, exist_ok=True); os.makedirs(R + '/shots', exist_ok=True); P = T.replace('\\', '/')
E = [e for a, b in LINKS for e in ((a, b), (b, a))]; tour = [0, 1, 16, 1] + list(range(2, 16)); wd = pickle.load(open(BD + '/world.pkl', 'rb'))['edges']
step = ','.join(f'{E.index((a, b))}' for a, b in zip(tour, tour[1:])); hd = ','.join(str(e[2] * 8) for e in wd)
BODY = r'''local f,k,ln,st,inp=0,1,-1,{{}},{{}} local S={{{step}}} local H={{{hd}}} local mt=emu.memType.nesDebug local log=io.open("{P}/log.txt","w")
local DN={{}} local shots={{{','.join(f'[{s}]=true' for s in shots)}}} local function rd(a) return emu.read(a,mt) end
local function ang() return rd($angh)*256+rd($angl) end local function dl(x) return (x-ang()+512)%1024-512 end
local function turn(d) if d>0 then inp.right=true else inp.left=true end end
emu.addEventCallback(function() emu.setInput(inp,0) end, emu.eventType.inputPolled)
emu.addMemoryCallback(function() local z=emu.getState() local l=z['ppu.scanline'] if l<0 then l=261 end if l<241 then l=l+262 end if l>(st.nmi or 0) then st.nmi=l log:write("vblank work ends line "..l.."\\n") end end, emu.callbackType.exec, $music)
emu.addMemoryCallback(function() log:write("f"..f.." ENDING kills="..rd($kills).." hp="..rd($hp).."\\n") log:flush() end, emu.callbackType.exec, $ending)
emu.addMemoryCallback(function() log:write("f"..f.." DIED\\n") k=1 log:flush() end, emu.callbackType.exec, $died)
emu.addEventCallback(function() f=f+1 inp={{}} local m,n=rd($mode),rd($node)
if m~=st.m or n~=ln then if m==3 and st.m==1 then if st.bk then st.bk=nil k=k-1 log:write("stepping back\\n") for q=4,40,9 do shots[f+q]=true end else k=k+1 end end st.m=m ln=n log:write("f"..f.." node="..n.." mode="..m.." zone="..rd($act).." hp="..rd($hp).." armor="..rd($ward).." ammo="..rd($ammoa).."/"..rd($ammoa+1).." kills="..rd($kills).."\\n") log:flush() end
if m==0 then inp.start=(f%40)<4 and f>90 end
if m==1 then local best,bd=nil,9999
 for i=0,2 do if rd($e_on+i)==1 and rd($e_st+i)~=5 then local d=dl(rd($e_h+i)*256+rd($e_l+i)-128) if math.abs(d)<math.abs(bd) then bd=d best=i end end end
 if best then if math.abs(bd)>12 then turn(bd) end if math.abs(bd)<20 and ({skill}==0 or f%200<70) then inp.a=true end
 elseif {skill}==2 and (rd($br_on)==1 or rd($br_on+1)==1) then local i=rd($br_on)==1 and 0 or 1 local d=dl((rd($br_h+i)%4)*256+rd($br_l+i)-128) if math.abs(d)>10 then turn(d) else inp.a=true end if (st.sn or -1)~=n then st.sn=n shots[f+2]=true end if f%60==0 then log:write("f"..f.." aim node="..n.." i="..i.." d="..d.." ang="..ang().." ammo="..rd($ammoa).."/"..rd($ammoa+1).." wpn="..rd($wpn).." cool="..rd($cool).."\\n") end
 elseif rd($itemon)==1 then turn(dl(rd($itemh)*256+rd($iteml)-128))
 elseif {skill}==3 and rd($cleared)==1 and k>1 and not DN[k] then st.bk=true DN[k]=true
 elseif st.bk then local d=dl(H[S[k-1]+1]) if math.abs(d)>48 then turn(d) else inp.down=true end
 elseif rd($cleared)==1 and rd($autow)==0 then local e=S[k] if e then local d=dl(H[e+1]) if math.abs(d)>48 then turn(d) else inp.up=true end else local d=dl(%d) if math.abs(d)>40 then turn(d) else inp.up=true end end end
end
if {skill}==2 then
 if m==3 and st.pm~=3 and (n==3 or n==12 or n==14) then for q=7,55,12 do shots[f+q]=true end end st.pm=m
 for i=0,1 do local b=rd($br_on+i) if b==2 and st['b'..i]~=2 then shots[f+3]=true log:write("f"..f.." barrel "..i.." blew hp="..rd($hp).." kills="..rd($kills).."\\n") end st['b'..i]=b end
end
if shots[f] then local h=io.open(string.format("{P}/%05d.png",f),"wb") h:write(emu.takeScreenshot()) h:close() end
if f>={frames} then log:close() emu.stop(0) end end, emu.eventType.endFrame)
'''
def main():
    ex = pickle.load(open(BD + '/sym.pkl', 'rb')).get('EXITC', 32) * 8
    src = open(os.path.join(D, 'bot10.py')).read(); body = src.split("BODY = r'''", 1)[1].split("'''", 1)[0]
    txt = eval("f'''" + body + "'''", {**globals()}).replace('dl(%d)', f'dl({ex})'); txt = re.sub(r'\$(\w+)', lambda m: str(sym[m[1]]), txt)
    lp = T + '/t.lua'; open(lp, 'w').write(txt)
    for x in os.listdir(T):
        if x.endswith('.png'): os.remove(T + '/' + x)
    r = subprocess.run([r'D:\RetroGameIdeas\tools\Mesen\Mesen.exe', '--testrunner', R + '/' + os.environ.get('DOOM_ROM', 'doom_v10.nes'), lp, '--timeout=100'], capture_output=True, text=True, timeout=110); print(name, r.returncode, (r.stdout + r.stderr)[-500:]); print(open(T + '/log.txt').read())
    im = [Image.open(T + '/' + x).convert('RGB') for x in sorted(os.listdir(T)) if x.endswith('.png')]
    if im:
        W = Image.new('RGB', (2048, -(-len(im) // 4) * 480))
        for i, q in enumerate(im): W.paste(q.resize((512, 480), 0), (i % 4 * 512, i // 4 * 480))
        W.save(R + f'/shots/{name}.png')
main()
