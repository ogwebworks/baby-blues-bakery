// The walk as a length of scrolling, in screens: a short place to stand at each stop, and how long each stretch between them takes.
export const EDGE=['street','door','door_open','shop','case','counter','deli','fridge'];
const STAY=[.05,.05,.03,.1,.1,.1,.1,.15], GO=[1.5,.9,1.6,1,1.05,1.05,.95];
export const LEGS=['street_door','open','door_shop','shop_case','case_counter','counter_deli','deli_fridge'];
export const SPAN=[]; let y=0; EDGE.forEach((n,i)=>{ SPAN.push([y,y+STAY[i]]); y+=STAY[i]+(GO[i]||0) }); // where each stop starts and ends
export const TOTAL=+y.toFixed(3);
