import math, os
from flask import Flask, request, jsonify, render_template_string, send_from_directory
app = Flask(__name__)
FACTORS = {
 "R-22":1.0000,"R-123":1.2405,"R-124":1.1425,"R-134a":1.0114,
 "R-401A":0.9927,"R-401B":0.9920,"R-402A":0.9293,"R-402B":0.9433,
 "R-404A":0.8682,"R-407C":0.9473,"R-408A":0.8853,"R-409A":1.0278,
 "R-410A":0.8794,"R-507":0.8674,
}
# DuPont Suva handbook, Section 1 p.12: R-22 capacities at 90F, 90% full,
# density 72.71 lb/ft3. Table values run ~0.865 of a plain cylinder
# (dished heads / internal volume) - calibrated against the printed table.
CAL = 0.865
def charge(refrigerant, diameter_in, length_in, fill_pct=90.0):
    vol_ft3 = math.pi * (diameter_in/2)**2 * length_in / 1728.0
    lbs_r22 = vol_ft3 * 72.71 * (fill_pct/100.0) * CAL
    return lbs_r22 * FACTORS[refrigerant], lbs_r22, vol_ft3

PAGE = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Refrigerant Receiver Charge Calculator</title>
<style>body{font-family:system-ui,sans-serif;max-width:480px;margin:2rem auto;padding:0 1rem}
label{display:block;margin:1rem 0 .3rem;font-weight:600}input,select{width:100%;padding:.7rem;font-size:1.1rem;box-sizing:border-box}
#out{font-size:2rem;font-weight:700;margin-top:1.5rem}#sub{color:#555}</style></head><body>
<h1>Refrigerant Receiver Calculator</h1>
<p>DuPont Suva handbook basis: R-22 at 90&deg;F, 90% full, converted by refrigerant factor.</p>
<label>Refrigerant type</label><select id=r></select>
<label>Diameter (inches)</label><input id=d type=number step=any inputmode=decimal placeholder="e.g. 12.75">
<label>Height / Length (inches)</label><input id=h type=number step=any inputmode=decimal placeholder="e.g. 72">
<label>Fill %</label><input id=f type=number step=any value=90>
<div id=out></div><div id=sub></div>
<hr><h2>Source document</h2>
<p><a href="/handbook.pdf" download>Download the DuPont Refrigerant Piping Handbook (PDF)</a> — the source for the receiver capacities and conversion factors above (Section 1, Refrigerant Receivers).</p>
<h2>PT chart / superheat / subcooling</h2>
<label>Refrigerant</label><select id=pr></select>
<label>Saturation temperature (&deg;F) &rarr; pressure</label><input id=pt type=number step=any placeholder="e.g. 40">
<div id=pout></div>
<label>Suction pressure (psig) + suction line temp (&deg;F) &rarr; superheat</label>
<input id=sp type=number step=any placeholder="psig"><input id=st type=number step=any placeholder="line temp F" style="margin-top:.4rem">
<div id=shout></div>
<label>Liquid pressure (psig) + liquid line temp (&deg;F) &rarr; subcooling</label>
<input id=lp type=number step=any placeholder="psig"><input id=lt type=number step=any placeholder="line temp F" style="margin-top:.4rem">
<div id=scout></div>
<h2>Conversion factors (DuPont)</h2><div id=factors></div>
<script>
const PTREF=["R-22","R-410A","R-404A","R-134a","R-407C","R-507","R-32","R-1234yf"];
const pr=document.getElementById('pr');
PTREF.forEach(k=>{let o=document.createElement('option');o.value=k;o.textContent=k;pr.appendChild(o)});
async function ptcalc(){
 const t=document.getElementById('pt').value;
 if(t){const j=await (await fetch(`/api/pt?refrigerant=${pr.value}&temp_f=${t}`)).json();
  document.getElementById('pout').textContent=j.error?j.error:`${t}°F = ${j.pressure_psig} psig`;}
 const sp=document.getElementById('sp').value,st=document.getElementById('st').value;
 if(sp&&st){const j=await (await fetch(`/api/superheat?refrigerant=${pr.value}&pressure_psig=${sp}&line_temp_f=${st}`)).json();
  document.getElementById('shout').textContent=j.error?j.error:`Sat ${j.sat_temp_f}°F, superheat ${j.superheat_f}°F`;}
 const lp=document.getElementById('lp').value,lt=document.getElementById('lt').value;
 if(lp&&lt){const j=await (await fetch(`/api/subcooling?refrigerant=${pr.value}&pressure_psig=${lp}&line_temp_f=${lt}`)).json();
  document.getElementById('scout').textContent=j.error?j.error:`Sat ${j.sat_temp_f}°F, subcooling ${j.subcooling_f}°F`;}
}
document.querySelectorAll('#pr,#pt,#sp,#st,#lp,#lt').forEach(e=>e.addEventListener('input',ptcalc));
document.getElementById('factors').innerHTML='<table>'+Object.entries(F).map(([k,v])=>`<tr><td>${k}</td><td>${v}</td></tr>`).join('')+'</table>';
</script>
<footer style="margin-top:3rem;color:#777;font-size:.9rem">Free for public use. Built and hosted by <a href="https://fullsitesolutions.com">FullSite Solutions</a>.</footer>
<script>
const F=__FACTORS__;
const r=document.getElementById('r');
Object.keys(F).forEach(k=>{let o=document.createElement('option');o.value=k;o.textContent=k;r.appendChild(o)});
function calc(){
 const d=parseFloat(document.getElementById('d').value),h=parseFloat(document.getElementById('h').value),
 f=parseFloat(document.getElementById('f').value)||90;
 if(!d||!h){document.getElementById('out').textContent='';document.getElementById('sub').textContent='';return}
 const vol=Math.PI*Math.pow(d/2,2)*h/1728, r22=vol*72.71*(f/100)*0.865, lbs=r22*F[r.value];
 document.getElementById('out').textContent=lbs.toFixed(1)+' lbs '+r.value;
 document.getElementById('sub').textContent='R-22 rated capacity '+r22.toFixed(1)+' lbs x factor '+F[r.value]+' | receiver volume '+vol.toFixed(2)+' ft3';
}
document.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',calc));
</script></body></html>"""

@app.route("/")
def index():
    import json
    return render_template_string(PAGE.replace("__FACTORS__", json.dumps(FACTORS)))

@app.route("/api/calculate")
def api():
    refrigerant = request.args.get("refrigerant","R-22")
    if refrigerant not in FACTORS:
        return jsonify(error="unknown refrigerant", valid=sorted(FACTORS)), 400
    try:
        d=float(request.args["diameter_in"]); h=float(request.args["length_in"])
        fill=float(request.args.get("fill_pct",90))
    except (KeyError,ValueError):
        return jsonify(error="diameter_in and length_in required (inches)"),400
    lbs,r22,vol=charge(refrigerant,d,h,fill)
    return jsonify(refrigerant=refrigerant,diameter_in=d,length_in=h,fill_pct=fill,
                   charge_lbs=round(lbs,2),r22_capacity_lbs=round(r22,2),
                   factor=FACTORS[refrigerant],volume_ft3=round(vol,3))


FLUIDS={"R-22":"R22","R-410A":"R410A","R-404A":"R404A","R-134a":"R134a","R-407C":"R407C","R-507":"R507A","R-32":"R32","R-1234yf":"R1234yf"}
def _sat_pressure_psig(ref,temp_f):
    from CoolProp.CoolProp import PropsSI
    t_k=(temp_f-32)*5/9+273.15
    pa=PropsSI("P","T",t_k,"Q",0,FLUIDS[ref])
    return pa/6894.757-14.696
def _sat_temp_f(ref,psig):
    from CoolProp.CoolProp import PropsSI
    pa=(psig+14.696)*6894.757
    t_k=PropsSI("T","P",pa,"Q",0,FLUIDS[ref])
    return (t_k-273.15)*9/5+32
@app.route("/handbook.pdf")
def handbook():
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)),
        "DuPont-Refrigerant-Piping-Handbook.pdf",as_attachment=True)
@app.route("/api/pt")
def api_pt():
    ref=request.args.get("refrigerant","R-22")
    if ref not in FLUIDS: return jsonify(error="unknown refrigerant",valid=sorted(FLUIDS)),400
    try: t=float(request.args["temp_f"])
    except (KeyError,ValueError): return jsonify(error="temp_f required"),400
    try: return jsonify(refrigerant=ref,temp_f=t,pressure_psig=round(_sat_pressure_psig(ref,t),1))
    except Exception as e: return jsonify(error=str(e)),400
def _sh_sc(kind):
    ref=request.args.get("refrigerant","R-22")
    if ref not in FLUIDS: return jsonify(error="unknown refrigerant",valid=sorted(FLUIDS)),400
    try:
        psig=float(request.args["pressure_psig"]); line=float(request.args["line_temp_f"])
    except (KeyError,ValueError): return jsonify(error="pressure_psig and line_temp_f required"),400
    try:
        sat=_sat_temp_f(ref,psig)
        val=(line-sat) if kind=="superheat" else (sat-line)
        return jsonify(refrigerant=ref,pressure_psig=psig,line_temp_f=line,
                       sat_temp_f=round(sat,1),**{kind+"_f":round(val,1)})
    except Exception as e: return jsonify(error=str(e)),400
@app.route("/api/superheat")
def api_sh(): return _sh_sc("superheat")
@app.route("/api/subcooling")
def api_sc(): return _sh_sc("subcooling")

@app.route("/health")
def health(): return jsonify(ok=True)

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",8080)))
