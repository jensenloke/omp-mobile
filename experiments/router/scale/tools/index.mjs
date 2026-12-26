import {constants,lstatSync,readFileSync,readdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {device,isDevice} from './native.mjs'

// The dispatch allowlist is independent of the model, router and test labels.
const names=['notes.txt','budget.txt','plan.txt']
const captures={'lake.jpg':'2026-01-04','hill.jpg':'2026-01-16','bay.jpg':'2026-01-09'}
const apps=['Atlas','Beacon','Cedar']
const limits=[1,2,3]
const allowed={
  find:['note','plan','bud'],read:names,contains:['blue','green','red'],
  recent:limits,largest:limits,biggest:limits,photoinfo:Object.keys(captures),
  installed:[...apps,'Dune'],version:apps,permissions:apps,
  appcount:[null],filecount:[null],photocount:[null]
}
export function validate(id,arg=null){
  if(isDevice(id))return arg===null
  return typeof id==='string' && Object.hasOwn(allowed,id) && allowed[id].includes(arg)
}

const root=new URL('./fixtures/',import.meta.url)
const expected={
  'files/budget.txt':'44e15c1f5f3aebbe2a6b095b601829de9a66feb7ae44f26470b176d2d55e338c',
  'files/notes.txt':'b46c717b5dab73a2ce6633669ede7415ac94d9a3dba2f4f9d1417010aff2fc3b',
  'files/plan.txt':'beacdd49a03b93d4e2f704804310cdd5a03bf7ff5f5e4c2e5abd9fcca8218450',
  'photos/bay.jpg':'e19e59f6e5701e5a76fb1effbca4c54a983071e18f8620f286369c996740a83c',
  'photos/hill.jpg':'5e6f7dcfecf193ac67d4ffe047df07294089840740a33c5d3c83d79e4eb6e5b0',
  'photos/lake.jpg':'a322108ad193eb47cbc848d10aa16d8cb6627077730ebe825eac8dd527bcf193',
  'apps.json':'cd767493a62dbb4cd4a7ad30363125bfed2f9049f9a66b0f65ba995205795a2e'
}
function dir(path){
  const url=new URL(path,root)
  if(!lstatSync(url).isDirectory())throw Error('Invalid fixture directory')
  return url
}
function bytes(path){
  if(!Object.hasOwn(expected,path))throw Error('Unknown fixture')
  const file=new URL(path,root), info=lstatSync(file)
  if(!info.isFile()||info.size>1024)throw Error('Invalid fixture')
  const buf=readFileSync(file,{flag:constants.O_RDONLY|constants.O_NOFOLLOW})
  if(createHash('sha256').update(buf).digest('hex')!==expected[path])throw Error('Fixture mismatch')
  return buf
}
function list(group){
  const want=group==='photos'?Object.keys(captures):names
  const entries=readdirSync(dir(group),{withFileTypes:true})
  if(entries.length!==want.length||entries.some(e=>!e.isFile()||!want.includes(e.name)))throw Error('Invalid inventory')
  return entries.map(e=>e.name).sort()
}
function largest(group,n){
  const rows=list(group).map(name=>({name,size:bytes(group+'/'+name).length}))
  return rows.sort((a,b)=>b.size-a.size).slice(0,n).map(row=>row.name+' ('+row.size+' bytes)').join(', ')
}
function fixture(id,arg){
  dir('.')
  switch(id){
    case 'filecount':return list('files').length
    case 'find':return list('files').filter(name=>name.includes(arg)).join(', ')
    case 'read':
      dir('files')
      return JSON.stringify(bytes('files/'+arg).toString('utf8'))
    case 'contains':return list('files').filter(name=>bytes('files/'+name).toString('utf8').includes(arg)).join(', ')
    case 'largest':return largest('files',arg)
    case 'photocount':return list('photos').length
    case 'recent':return list('photos').sort((a,b)=>Date.parse(captures[b])-Date.parse(captures[a])).slice(0,arg).join(', ')
    case 'biggest':return largest('photos',arg)
    case 'photoinfo':{
      dir('photos')
      // Pinned baseline JPEGs only. Parse width and height from the SOF0 marker.
      const data=bytes('photos/'+arg), offset=data.indexOf(Buffer.from([255,192]))
      if(offset<0)throw Error('Missing image dimensions')
      return data.readUInt16BE(offset+7)+' x '+data.readUInt16BE(offset+5)+' px'
    }
    case 'appcount':case 'installed':case 'version':case 'permissions':{
      const inventory=JSON.parse(bytes('apps.json').toString('utf8'))
      if(id==='appcount')return Object.keys(inventory).length
      if(id==='installed')return Object.hasOwn(inventory,arg)
      return id==='version'?inventory[arg].version:JSON.stringify(inventory[arg].permissions)
    }
    default:throw Error('Unknown fixture tool')
  }
}
export async function execute(id,arg=null){
  if(!validate(id,arg))throw Error('Forbidden tool or argument')
  if(isDevice(id))return device(id)
  const value=fixture(id,arg)
  if(value==null||value==='')throw Error('Unverified fixture result')
  return {text:'Fixture '+id+(arg===null?'':' '+arg)+': '+value,fields:[id],verified:true}
}
