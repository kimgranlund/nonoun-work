import {createRequire} from 'node:module'
import {resolve} from 'node:path'
import test from 'node:test'
import assert from 'node:assert/strict'
import {policy,placement,compose} from '../scripts/icon-modifiers.mjs'
import {draw} from '../scripts/pickup-art.mjs'

for (const [field,value] of Object.entries({
  limit:2,displacement:1,slashAngle:30,paint:['modifier','base']
})) test('Unsupported '+field+' names the rule',()=>{
  const rules={...policy,[field]:value}
  assert.throws(()=>compose(draw({size:32}),['disabled'],{size:32,rules}),new RegExp(field))
})

test('Family drawings compete by family priority and must fit the badge',()=>{
  const rules={...policy,priority:{...policy.priority,minus:5},marks:{...policy.marks,minus:'M-3 0H3'}}
  const result=compose(draw({size:32}),['warning','minus'],{size:32,rules})
  assert.equal(result.plan.id,'minus')
  assert.deepEqual(result.plan.omitted,['warning'])
  assert.ok(result.svg.includes(rules.marks.minus))
  rules.marks.minus='M-4 -4L4 4'
  assert.throws(()=>placement(['minus'],{size:32,rules}),/Oversize drawing for minus/)
})

test('A missing family drawing names the modifier even if another would win',()=>{
  const rules={...policy,priority:{...policy.priority,minus:0}}
  assert.throws(()=>placement(['minus','warning'],{size:32,rules}),/Missing drawing for minus/)
})

test('The old anchor would cut the windshield even though it misses the wheels',()=>{
  const rules={...policy,anchors:{...policy.anchors,end:[26,6]}}
  assert.ok(placement(['add'],{size:32,rules}).fallback)
})

test('No modifier returns the original drawing byte for byte',()=>{
  for (const size of [16,32]) for (const cab of ['before','after']) {
    const base=draw({size,cab}), original=base.svg
    assert.equal(compose(base,[],{size}).svg,original)
  }
})

const project=process.env.DESIGN_PLAYWRIGHT
test('Rendered masks preserve the windshield and wheels, isolate the mark and keep the dot',
  {skip:!project && 'Set DESIGN_PLAYWRIGHT to a project with Playwright and Chromium'},async t=>{
  const {chromium}=createRequire(resolve(project,'package.json'))('playwright')
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH})
  t.after(()=>browser.close())
  const page=await browser.newPage()
  for (const size of [32,16]) for (const rtl of [false,true]) {
    const base=draw({size})
    const icons=Object.keys(policy.priority).map(id=>compose(base,[id],{size,rtl}).svg)
    // Ink behind every possible cut exposes the hole even in an empty corner.
    const solid={parts:{panel:'<rect width="32" height="32" fill="black"/>'}}
    const {svg:warning,plan:{at,diameter}}=compose(solid,['warning'],{size,rtl})
    const result=await page.evaluate(async ({original,icons,warning,size,rtl,at,diameter})=>{
      const canvas=document.createElement('canvas')
      let scale, side
      const ctx=canvas.getContext('2d',{willReadFrequently:true})
      async function pixels(svg) {
        const img=new Image()
        img.src='data:image/svg+xml,'+encodeURIComponent(svg)
        await img.decode()
        ctx.clearRect(0,0,side,side)
        ctx.drawImage(img,0,0,side,side)
        const data=ctx.getImageData(0,0,side,side).data
        return (x,y)=>data[4*(Math.floor(y*scale)*side+Math.floor(x*scale))+3]
      }
      const loss=[]
      // Compare both the native raster and a fine sample of the same SVG.
      for (scale of [size/32,16]) {
        side=32*scale
        canvas.width=canvas.height=side
        const reference=await pixels(original)
        for (const svg of icons) {
          const painted=await pixels(svg)
          let lost=0
          for (let y=6;y<28;y+=1/scale) for (let x=2;x<29;x+=1/scale) {
            // The windshield and both wheels, including their round outer edges.
            if ((x>=19 && x<28 && y<18 && x-y>=8) ||
                Math.hypot(x-8,y-23)<4.1 || Math.hypot(x-24,y-23)<4.1)
              if (reference(x,y)>painted(x,y)) lost++
          }
          loss.push(lost)
        }
      }
      async function inspect(fault) {
        const doc=new DOMParser().parseFromString(warning,'image/svg+xml')
        const cut=doc.querySelector('mask circle')
        const dot=doc.querySelector('g[transform] circle')
        if (fault==='patch') {
          const patch=cut.cloneNode()
          patch.setAttribute('fill','white')
          doc.documentElement.insertBefore(patch,dot.parentNode)
        }
        if (fault==='gap') cut.setAttribute('r',diameter/2+0.5)
        if (fault==='dot') dot.setAttribute('r',0.01)
        const alpha=await pixels(new XMLSerializer().serializeToString(doc))
        const [x,y]=at, step=rtl?1:-1, r=diameter/2
        let radius=r/2
        while (radius<8 && alpha(x+step*radius,y)<128) radius+=1/scale
        let area=0
        for (let i=-2;i<2;i+=1/scale) for (let j=0.35*r;j<r;j+=1/scale)
          area+=alpha(x+i,y+j)/(255*scale*scale)
        if (radius<r) return 'opaque'
        if (Math.abs(radius-r-1)>0.1) return 'gap'
        if (Math.abs(area-Math.PI*(r/5)**2)>0.2) return 'dot'
        return 'ok'
      }
      const checks=[]
      for (const fault of ['none','patch','gap','dot']) checks.push(await inspect(fault))
      return {loss,checks}
    },{original:base.svg,icons,warning,size,rtl,at,diameter})
    assert.deepEqual(result,{loss:[0,0,0,0,0,0,0,0],checks:['ok','opaque','gap','dot']},size+' rtl='+rtl)
  }
})
