import './node-version.mjs';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {prepare,propose} from './icon-exchange.mjs'
import {measureIcon} from './icon-geometry.mjs'

const [source,intent,output,replyFile,...extra] = process.argv.slice(2)
if (!source || !intent || !output || extra.length)
  throw Error('Usage: node scripts/author.mjs family.json intent new-directory [reply.json]')
const read = file => JSON.parse(readFileSync(file,'utf8'))
const family = read(source)
if (!family.authoring) throw Error('Expected an authoring record')
const brief = prepare(family,intent)
const files = new Map([['brief.json',brief]])
if (brief.question) {
  console.log(brief.question)
} else if (replyFile) {
  const reply = read(replyFile)
  const rows = propose(brief,reply)
  const icons = [], reports = []
  for (const {size,master,before,after} of rows) {
    const {box,grid} = brief.slots.find(s=>s.master===master).resolution.values
    for (const [stage,art] of Object.entries({before,after})) {
      const id = stage+'-'+size
      const drawing = {id,size,box,step:grid??Math.max(...box)/32,paths:art.paths}
      icons.push(drawing)
      files.set(id+'.svg',art.svg)
      const {state,style,role} = family.authoring
      for (const deviceScale of [1,2]) {
        const report = measureIcon({...drawing,name:master,revision:brief.sourceRevision,
          family:brief.family,role,state,style,construction:'paths'}, {cssSize:size,deviceScale})
        reports.push(report)
      }
    }
  }
  files.set('reply.json',reply)
  files.set('review.json',rows)
  files.set('measurements.json',reports)
  files.set('catalogue.json',{title:brief.intent,referencePx:Math.max(...rows.map(r=>r.size)),icons})
}
// Validate the whole proposal first. A previous review is never overwritten.
mkdirSync(output)
for (const [file,data] of files) writeFileSync(join(output,file),
  typeof data==='string'?data:JSON.stringify(data,null,2)+'\n',{flag:'wx'})
