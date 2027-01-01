export function proof(rows, sketch, neighbours) {
  const options = ['before', 'after', 'rejected']
  const labels = ['Before', 'After', 'Rejected window']
  const ground = theme => `<div class="ground ${theme}">
    <b>${theme}</b>${labels.map(label => `<b>${label}</b>`).join('')}
    ${rows.map(row => `<strong>${row.size} px</strong>${options.map(key =>
      `<span role="img" aria-label="${row.size} px ${key}">${row[key].svg}</span>`).join('')}`).join('')}
  </div>`
  const detail = ({size, before, after, minimum}) => {
    const px = units => units * size / 32
    return `<figure><div class="plot" role="img" aria-label="Aligned ${size} px outlines">
      ${before.svg}${after.svg}
    </div><figcaption><strong>${size} px master</strong>
      <div>${px(before.gap)} → ${px(after.gap)} px gap</div>
      <div>Minimum ${px(minimum)} px</div>
    </figcaption></figure>`
  }
  return `<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Electric pickup | Transit study</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f5f5f0;color:#172837;font:14px/1.4 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1104px;margin:auto;padding:22px 32px}
header,.heading{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
header{border-bottom:2px solid;padding-bottom:13px}
h1,h2,p,figure{margin:0}
h1{font-size:30px;letter-spacing:-1px}
h2{font-size:18px;letter-spacing:-.4px}
small,b{font-size:11px;font-weight:650;letter-spacing:1.2px;text-transform:uppercase}
small{color:#37665e}
section{padding:15px 0;border-bottom:1px solid #c6ceca}
.heading{margin-bottom:10px}
p,figcaption{color:#465767}
.pair,.references,footer{display:grid;gap:12px;grid-template-columns:1fr 1fr}
.ground{display:grid;grid-template-columns:64px 1fr 1fr 1.45fr;align-items:center;text-align:center;padding:10px 6px;grid-template-rows:24px 40px 44px}
.light{background:white}
.dark{color:white;background:#172837}
.ground span{display:grid;place-items:center}
.ground b{letter-spacing:.45px}
figure{display:flex;align-items:center;gap:18px}
.plot{position:relative;width:160px;height:160px;flex:none;background-color:white;background-image:linear-gradient(#e5edeb 1px,transparent 1px),linear-gradient(90deg,#e5edeb 1px,transparent 1px);background-size:10px 10px}
.plot svg{position:absolute;inset:0;width:100%;height:100%;mix-blend-mode:multiply}
.plot svg:first-child,.before{color:#b64b22}
.plot svg:last-child,.after{color:#007970}
figcaption strong{display:block;color:#172837;margin-bottom:5px}
.legend{display:flex;gap:18px;font-weight:600}
.legend span:before{display:inline-block;content:"";width:10px;height:10px;background:currentColor;margin-right:6px}
.note{margin-top:10px}
.references{grid-template-columns:160px repeat(3,1fr);gap:22px;align-items:center}
.references strong{display:flex;align-items:center;gap:10px;text-transform:capitalize;margin-bottom:4px}
.references small{letter-spacing:.5px}
.sketch{text-align:center;background:#eceee6}
.sketch svg{display:block;width:104px;height:104px;margin:auto}
footer{padding-top:14px;gap:28px}
footer strong{display:block;margin-bottom:3px}
@media(max-width:840px){
main{padding:16px}
.pair,footer{grid-template-columns:1fr}
.references{grid-template-columns:1fr 1fr}
figure{gap:12px}
.ground b{font-size:10px;letter-spacing:0}
footer{gap:14px}
}
@media(max-width:490px){.references{grid-template-columns:1fr}.plot{width:128px;height:128px;background-size:8px 8px}}
@media print{*{print-color-adjust:exact}main{padding:0}}
</style>
<main>
<header><h1>Electric pickup</h1><small>Transit study / Draft</small></header>
<section>
<div class="heading"><h2>Actual size</h2><p>Use 100% browser zoom. Compare the bolt and cab on both backgrounds.</p></div>
<div class="pair">${ground('light')}${ground('dark')}</div>
<p class="note"><strong>Rejected window</strong> &nbsp; The extra line crowds the cab at 16 px. Leaving it open gives the bolt more emphasis.</p>
</section>
<section>
<div class="heading"><h2>Enlarged overlay</h2><div class="legend"><span class="before">Before</span><span class="after">After</span><span>Shared outline</span></div></div>
<div class="pair">${rows.map(detail).join('')}</div>
<p class="note">The cab post moves right while the wheels stay aligned. The gap measures the distance between the bolt and post edges in CSS pixels. Rasterization can change how much clear space you see.</p>
</section>
<section>
<div class="heading"><h2>Sketch and family references</h2></div>
<div class="references"><div class="sketch">${sketch}</div>
${neighbours.map(({svg,id,status,reason}) => `<div><strong>${svg}${id} <small>${status}</small></strong><p>${reason}</p></div>`).join('')}
</div>
</section>
<footer>
<div><strong>Recognition check pending</strong><p>Hide the labels and ask viewers to name the vehicle and the power source at each size.</p></div>
<div><strong>Consumer check pending</strong><p>Render both sizes in the target interface. Check the stroke, spacing and contrast on both backgrounds.</p></div>
</footer>
</main></html>`
}

export function modifierProof(treatments) {
  const table = (size,rtl) => treatments.filter(t=>t.size===size && t.rtl===rtl)
    .map(({plan,svg})=>`<div><b>${plan.id}</b><span>${svg}</span><span>${svg.replaceAll('cut-','negative-')}</span></div>`).join('')
  return `<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Modifier proof</title>
<style>
*{box-sizing:border-box}
body{max-width:880px;margin:auto;padding:24px;color:#192e40;background:#f5f5f0;font:15px/1.5 system-ui,sans-serif}
h1{margin:0}h2{font-size:17px;border-top:2px solid;padding-top:12px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:24px}
div{display:grid;grid-template-columns:28% 36% 36%;align-items:center}
span{height:52px;background:white;display:grid;place-items:center}
span:last-child{color:white;background:#192e40}
b{font-weight:500;text-transform:capitalize}
</style><h1>Pickup modifiers</h1>
<p>Check the clearance on both grounds at 100% zoom. The badge follows reading direction.
The truck and slash keep their physical orientation.</p>
<main>${[16,32].flatMap(size=>[false,true].map(rtl=>
  `<section><h2>${size} px · ${rtl?'Right to left':'Left to right'}</h2>${table(size,rtl)}</section>`)).join('')}</main></html>`
}
