import {build} from "esbuild";
import {copyFileSync, readFileSync, readdirSync, writeFileSync} from "node:fs";
const out = "notes/static/notes/";
await build({entryPoints:["ui.js"], bundle:true, outfile:out+"ui.js", minify:true, legalComments:"inline"});
const font = "@fontsource/ibm-plex-sans-arabic";
for (const weight of [400,600,700]) {
  copyFileSync("node_modules/"+font+"/files/ibm-plex-sans-arabic-arabic-"+weight+"-normal.woff2",out+"plex-"+weight+".woff2");
}
let licenses = "Preline UI: https://github.com/htmlstreamofficial/preline\n";
for (const name of ["tailwindcss","flowbite","@popperjs/core","preline","lucide","chart.js","@kurkle/color",font]) {
  const dir = "node_modules/"+name+"/";
  const file = readdirSync(dir).find(name => /^licen[sc]e/i.test(name));
  licenses += "\n"+name+"\n"+readFileSync(dir+file,"utf8").trim()+"\n";
}
writeFileSync(out+"licenses.txt",licenses.replace(/[ \t]+$/gm,""));
