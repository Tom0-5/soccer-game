import { readFileSync } from 'node:fs';
const source=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const marker='const EMBEDDED_MARKET_DATA = ', endMarker=';let REAL_MARKET_POOL';
const start=source.indexOf(marker), end=source.indexOf(endMarker,start);
if(start<0||end<0) throw new Error('Embedded player data not found');
const data=JSON.parse(source.slice(start+marker.length,end));
const leagues=['J1','J2','J3','Premier League','La Liga','Bundesliga','Serie A','Ligue 1'];
const median=a=>{a=[...a].sort((x,y)=>x-y);const m=Math.floor(a.length/2);return a.length?(a.length%2?a[m]:(a[m-1]+a[m])/2):null};
const report={playerCount:data.players.length,leagues:{}};
for(const league of leagues){
 const p=data.players.filter(x=>x.league===league),ovr=p.map(x=>x.ovr),pot=p.map(x=>x.pot),value=p.map(x=>x.marketValueEur);
 const sources={};for(const x of p){const k=x.marketValueSource||'not recorded';sources[k]=(sources[k]||0)+1;}
 const ovr99=p.filter(x=>x.ovr>=99);
 const age24=p.filter(x=>Number(x.age)===24);\n const ageBirthDateMissing=p.filter(x=>!x.birthDate&&!x.birth_date&&!x.dob&&!x.dateOfBirth);\n const age24WithoutBirthDate=age24.filter(x=>!x.birthDate&&!x.birth_date&&!x.dob&&!x.dateOfBirth);
 const ovr99AgeDistribution={};for(const x of ovr99){const k=String(x.age??'unknown');ovr99AgeDistribution[k]=(ovr99AgeDistribution[k]||0)+1;}
 report.leagues[league]={count:p.length,ovrMedian:median(ovr),ovr95Plus:p.filter(x=>x.ovr>=95).length,ovr99Plus:ovr99.length,ovr99AgeDistribution,age24Count:age24.length,age24Percent:p.length?+(age24.length/p.length*100).toFixed(1):0,ageBirthDateMissing:ageBirthDateMissing.length,age24WithoutBirthDate:age24WithoutBirthDate.length,age24Ovr99Pot105:p.filter(x=>x.age===24&&x.ovr===99&&x.pot===105).length,potOver100:p.filter(x=>x.pot>100).length,marketValueMedian:median(value),marketValueUnder1m:p.filter(x=>x.marketValueEur<1).length,marketValueSources:sources,detailedPositionMissing:p.filter(x=>!x.mainPosition||['GK','DF','MF','FW'].includes(x.mainPosition)).length,subPositionMissing:p.filter(x=>!x.subPositions?.length).length,missingNationality:p.filter(x=>!x.nationality||x.nationality==='未確認').length};
}
console.log(JSON.stringify(report,null,2));