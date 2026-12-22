import{c as e}from"./index-wdlfwUpC.js";function t(e){return/^\/api\/materials\/\d+\/file(?:\?|$)/.test(String(e||``))}function n(e){return String(e).replace(/^\/api/,``)}function r(e,t){let n=/filename\*=UTF-8''([^;]+)/i.exec(e||``);if(n?.[1])try{return decodeURIComponent(n[1])}catch{}return/filename="?([^";]+)"?/i.exec(e||``)?.[1]||t}function i(e){return String(e||``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function a(e,t){let n=i(e||`Tài liệu học tập`);return`<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>${n} — EduSuggest-UTE</title>
  <style>
    body { margin: 0; padding: 32px 20px; background: #f8fafc; color: #0f172a; font-family: "Segoe UI", system-ui, -apple-system, sans-serif; }
    main { max-width: 880px; margin: 0 auto; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 28px 32px; box-shadow: 0 2px 10px rgba(15,23,42,.04); }
    h1 { margin: 0 0 16px; font-size: 18px; color: #112233; border-bottom: 1px solid #e2e8f0; padding-bottom: 12px; }
    pre { margin: 0; white-space: pre-wrap; word-break: break-word; font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size: 14px; line-height: 1.7; color: #1e293b; }
  </style>
</head>
<body>
  <main>
    <h1>${n}</h1>
    <pre>${i(t)}</pre>
  </main>
</body>
</html>`}async function o({id:i,fileUrl:o,title:s},{download:c=!1}={}){if(!o)throw Error(`Tài liệu chưa có tệp đính kèm.`);if(!t(o)){window.open(o,`_blank`,`noopener,noreferrer`);return}let l=c?null:window.open(`about:blank`,`_blank`);l&&(l.opener=null);try{let{data:t,headers:u}=await e.get(n(o),{params:c?{download:!0}:void 0,responseType:`blob`}),d=String(u[`content-type`]||t?.type||``),f=/^text\//i.test(d),p=t;if(f){let e=await t.text();if(c){let t=d.split(`;`)[0].trim()||`text/plain`;p=new Blob([`﻿`,e],{type:`${t}; charset=utf-8`})}else{let t=a(s||r(u[`content-disposition`],`Tài liệu #${i}`),e);p=new Blob([t],{type:`text/html; charset=utf-8`})}}let m=URL.createObjectURL(p);if(c){let e=document.createElement(`a`);e.href=m,e.download=r(u[`content-disposition`],s||`material-${i}`),document.body.appendChild(e),e.click(),e.remove()}else l?l.location.replace(m):window.open(m,`_blank`,`noopener,noreferrer`);window.setTimeout(()=>URL.revokeObjectURL(m),6e4)}catch(e){throw l?.close(),e}}export{o as n,t};