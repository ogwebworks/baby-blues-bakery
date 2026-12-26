// The guided tour. Each stop says where you are and what the arrow leads to; `film` is the walk that brings you there, `turn` which way the arrow points (0 is right).
export const TOUR=[
  {at:'street',go:'Come in',turn:-90},
  {at:'shop',film:'enter',title:'Come on in',line:['Cakes are straight ahead, breads and pies to the right.','Drag to look around, and click anything to see it up close.','Swipe sideways to look around, and tap anything to see it up close.'],go:'See the cakes',turn:-135,back:'Outside'},
  {at:'case',film:'case',title:'Cakes and pastries',line:['Custom cakes along the bottom. Cream puffs, napoleons, éclairs and cupcakes above.'],go:'Rolls and danishes',turn:0,back:'Back'},
  {at:'counter',film:'counter',title:'Rolls and danishes',line:['Cinnamon rolls, fruit danishes and croissants, in the stand on the counter.'],go:'Breads',turn:0,back:'Back'},
  {at:'deli',film:'deli',title:'Breads',line:['White, honey wheat and cinnamon bread on top, pound cakes underneath.'],go:'Pies',turn:0,back:'Back'},
  {at:'fridge',film:'fridge',title:'Pies',line:['Whole pies, desserts by the cup, and cannoli on the top shelf.'],go:'Design your own cake',turn:90,back:'Back'}];
