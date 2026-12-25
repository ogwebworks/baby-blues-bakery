// Everything a visitor can choose in the cake studio. Colours are [value, name].
export const ICING=[['#a9d3f0','Baby blue'],['#fdf8ef','White'],['#f9c6d3','Blush'],['#ee7fa3','Pink'],['#cf2036','Red'],['#ffe08a','Butter yellow'],['#a5dccd','Mint'],['#1c8c9b','Teal'],['#24376b','Navy'],['#c2abe2','Lavender'],['#5b3423','Chocolate'],['#2b2a2d','Black']];
export const ACCENT=[['#f48aae','Pink'],['#fdf8ef','White'],['#f7d5a6','Peach'],['#ffd766','Yellow'],['#d92b45','Red'],['#c3a5e6','Lavender'],['#6fb9dd','Blue'],['#3fa7a0','Teal'],['#d9ab4e','Gold'],['#5b3423','Chocolate']];
export const DRIP=[['','No drip'],['#4a2415','Chocolate'],['#fbf4e6','White chocolate'],['#d23a5e','Strawberry'],['#c98a3b','Caramel']];
export const LINER=[['#ffffff','White'],['#e0bb5c','Gold'],['#f08db0','Pink'],['#7fb8d8','Blue'],['#38363a','Black']];
export const SPONGE=[['#efcf92','Vanilla'],['#5a3322','Chocolate'],['#982236','Red velvet'],['#f5dc78','Lemon'],['#f0a9b4','Strawberry']];
export const FILLING=[['#c42d4d','Strawberry'],['#fdf6e8','Buttercream'],['#3a2115','Chocolate ganache'],['#fbf1df','Cream cheese'],['#f3cf3a','Lemon curd'],['#a8233f','Raspberry']];
export const SHAPES=[['round1','Round'],['round2','Two tiers'],['round3','Three tiers'],['heart','Heart'],['square','Square'],['sheet','Sheet']];
export const FINISH=[['smooth','Smooth'],['rustic','Rustic'],['ombre','Ombré']];
export const BORDER=[['shell','Shells'],['bead','Beads'],['rosette','Rosettes'],['','None']];
export const TOP=[['rosettes','Rosettes'],['roses','Sugar roses'],['flowers','Blossoms'],['berries','Dipped strawberries'],['sprinkles','Sprinkles'],['','Nothing']];
export const PIPING=[['swirl','Tall swirl'],['rose','Rose']];
export const CUPTOP=[['sprinkles','Sprinkles'],['berry','Strawberry'],['pearls','Sugar pearls'],['crumbs','Cookie crumbs'],['','Nothing']];
// Starting points a visitor can load with one press
export const START={'Birthday':{shape:'round1',icing:'#f9c6d3',drip:'#4a2415',border:'',top:'berries',msg:'Happy Birthday',mcol:'#fdf8ef',candles:true},'Wedding':{shape:'round3',icing:'#fdf8ef',border:'bead',bcol:'#fdf8ef',top:'roses',tcol:'#f7d5a6',msg:''},'Baby shower':{shape:'round2',icing:'#a9d3f0',finish:'ombre',border:'bead',bcol:'#fdf8ef',top:'flowers',tcol:'#fdf8ef',msg:''},'Garden':{shape:'round1',icing:'#1c8c9b',border:'shell',bcol:'#fdf8ef',top:'rosettes',tcol:'#ffd766',msg:'',finish:'rustic'}};
export const BASE={shape:'round1',icing:'#a9d3f0',finish:'smooth',drip:'',border:'shell',bcol:'#fdf8ef',top:'rosettes',tcol:'#f48aae',msg:'Happy Birthday',mcol:'#d92b45',candles:false,sponge:'#efcf92',filling:'#c42d4d'};
