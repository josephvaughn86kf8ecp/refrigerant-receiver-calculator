import math, os
from flask import Flask, request, jsonify, render_template_string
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
<div id=out></div><div id=sub></div><footer style="margin-top:3rem;color:#777;font-size:.9rem">Free for public use. Built and hosted by <a href="https://fullsitesolutions.com">FullSite Solutions</a>.</footer>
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

@app.route("/health")
def health(): return jsonify(ok=True)

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",8080)))
