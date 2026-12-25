// The walk as a length of scrolling, in screens: how long it rests at each stop and how long each stretch between them takes.
export const EDGE=['street','door','door_open','shop','case','counter','deli','fridge'];
const STAY=[.4,.12,.1,.5,.6,.45,.45,.5], GO=[1.25,.85,1.3,.75,.85,.85,.75];
export const LEGS=['street_door','open','door_shop','shop_case','case_counter','counter_deli','deli_fridge'];
export const SPAN=[]; let y=0; EDGE.forEach((n,i)=>{ SPAN.push([y,y+STAY[i]]); y+=STAY[i]+(GO[i]||0) }); // where each stop starts and ends
export const TOTAL=+y.toFixed(3);
