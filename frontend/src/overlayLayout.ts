/** Label collision avoidance; source and confirmation lines are not moved. */
export type LabelRect={x:number;y:number;w:number;h:number};
export function placeLabel(x:number,y:number,w:number,h:number,width:number,height:number,
  used:readonly LabelRect[],below=false):LabelRect|null{
  if(w>width-4||h>height-4||x+w<0||x>width||y+h<0||y>height)return null;
  const left=Math.max(2,Math.min(width-w-2,x));
  for(const offset of [0,1,-1,2,-2,3,-3]){
    const top=y+offset*(h+2)*(below?1:-1);
    if(top<2||top+h>height-2)continue;
    const candidate={x:left,y:top,w,h};
    if(!used.some(r=>left<r.x+r.w+2&&left+w+2>r.x&&top<r.y+r.h+2&&top+h+2>r.y))return candidate;
  }
  return null;
}
