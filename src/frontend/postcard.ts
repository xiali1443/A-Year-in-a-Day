import { drawSceneFrame } from '../scene/scene'
import { getTheme } from './theme'
import { graphemes, hourLabel, limitGraphemes } from './experience'

export interface PostcardContent {
  hour: number
  title?: string
  artist?: string
  note: string
  mode: 'demo' | 'listening' | 'playlist'
  year?: number
}

export function textLines(ctx: CanvasRenderingContext2D, text:string, maxWidth:number, maxLines=2) {
  const lines:string[]=[]
  let line=''
  let rest=graphemes(text.trim().replace(/\s+/g,' '))
  while(rest.length){
    const char=rest.shift()!
    const candidate=line+char
    if(line && ctx.measureText(candidate).width>maxWidth){
      lines.push(line);line=char
      if(lines.length===maxLines){
        let last=lines.pop()!
        while(last && ctx.measureText(last+'…').width>maxWidth) last=graphemes(last).slice(0,-1).join('')
        lines.push(last+'…');return lines
      }
    }else line=candidate
  }
  if(line) lines.push(line)
  return lines
}
function line(ctx:CanvasRenderingContext2D,x1:number,y1:number,x2:number,y2:number,color:string){
  ctx.strokeStyle=color;ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke()
}
export async function renderPostcard(data:PostcardContent):Promise<Blob>{
  await document.fonts?.ready
  const canvas=document.createElement('canvas');canvas.width=1080;canvas.height=1440
  const ctx=canvas.getContext('2d')
  if(!ctx) throw new Error('此浏览器无法生成图片')
  const serif='"Noto Serif CJK SC","Noto Serif SC","Songti SC",serif'
  const sans='"Noto Sans CJK SC","PingFang SC",sans-serif'
  const theme=getTheme(data.hour)
  const material=ctx.createLinearGradient(0,0,1080,1440)
  material.addColorStop(0,theme.paperGlow);material.addColorStop(.74,theme.paper);material.addColorStop(1,theme.paper)
  ctx.fillStyle=material;ctx.fillRect(0,0,1080,1440)
  ctx.fillStyle=theme.muted;ctx.font=`700 25px ${sans}`
  ctx.fillText('A YEAR IN A DAY',72,76)
  ctx.textAlign='right';ctx.fillText(data.mode==='demo'?'模拟数据 · DEMO':data.mode==='playlist'?'音乐收藏 · COLLECTION':String(data.year??'')+' · MY YEAR',1008,76);ctx.textAlign='left'
  line(ctx,72,99,1008,99,theme.line)
  await drawSceneFrame(ctx,72,125,936,858,data.hour)
  ctx.fillStyle=theme.text;ctx.font=`22px ${sans}`;ctx.fillText('我想留下的一刻  /  THE MOMENT I KEEP',72,1033)
  ctx.fillStyle=theme.accent;ctx.font=`600 68px ${serif}`;ctx.fillText(hourLabel(data.hour),72,1109)
  ctx.fillStyle=theme.text;ctx.font=`24px ${serif}`
  const song=data.title?data.title+(data.artist?' · '+data.artist:''):'这一刻，留给你自己。'
  let yy=1150
  for(const row of textLines(ctx,song,936,2)){ctx.fillText(row,72,yy);yy+=37}
  ctx.fillStyle=theme.ink;ctx.font=`34px ${serif}`
  if(data.note.trim()){
    for(const row of textLines(ctx,limitGraphemes(data.note,40),936,2)){ctx.fillText(row,72,yy+18);yy+=47}
  }
  line(ctx,72,1352,1008,1352,theme.line)
  ctx.fillStyle=theme.text;ctx.font=`20px ${sans}`;ctx.fillText('一年，听成一天。',72,1393)
  ctx.textAlign='right';ctx.fillText('THIS WINDOW IS YOURS.',1008,1393)
  const blob=await new Promise<Blob|null>(resolve=>canvas.toBlob(resolve,'image/png'))
  if(!blob) throw new Error('保存图像失败，请重试。')
  return blob
}
