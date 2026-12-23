const fs=require('fs')
const text=fs.readFileSync("Batch04_Paired_Explorer.html","utf8")
const source=text.split("<script>")[1].split("</script>")[0]
const document={view:{},buttons:{},getElementById(s){return this[s]}}
const stats=new Function('document',source+';for(const k of Object.keys(references)){paint(k);if(!document.view.innerHTML.includes("开发")||!document.buttons.innerHTML.includes("paint(this.dataset.key)"))throw Error(k)} return panels.length')(document)
console.log('JS render and five reference arms verified. Paired panels',stats)
