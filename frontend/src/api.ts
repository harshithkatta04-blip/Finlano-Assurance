export const SESSION_EXPIRED='finlano:session-expired';
let sessionEpoch=0;
let expiredEpoch=-1;
export const currentSessionEpoch=()=>sessionEpoch;
export const isCurrentSession=(epoch:number)=>epoch===sessionEpoch&&expiredEpoch!==epoch;
export async function api(path:string,method='GET',body?:unknown,keepalive=false){
 const epoch=sessionEpoch;
 const response=await fetch('/api'+path,{method,keepalive,credentials:'same-origin',headers:{'Content-Type':'application/json','X-Finlano':'1'},...(body===undefined?{}:{body:JSON.stringify(body)})});
 const result=await response.json().catch(()=>({detail:'Unexpected server response.'}));
 if(response.status===401&&path!=='/login'&&epoch===sessionEpoch&&expiredEpoch!==epoch){
   expiredEpoch=epoch;
   window.dispatchEvent(new Event(SESSION_EXPIRED));
 }
 if(!response.ok)throw new Error(typeof result.detail==='string'?result.detail:'Check the information entered and try again.');
 if(method==='POST'&&(path==='/login'||path==='/logout'))sessionEpoch++;
 return result;
}
