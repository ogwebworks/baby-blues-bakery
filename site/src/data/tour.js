// The guided tour. Each stop says where you are; `film` is the walk that brings you there.
// `spot` is the point in the shop its arrow points at when you see it from somewhere else (meters: east, north, up), `name` the words on that arrow. Bakes up to `till` meters east belong to that stop.
export const TOUR=[
  {at:'street',name:'Outside',spot:[-1.26,0,1.75]},
  {at:'shop',film:'enter',name:'Come in',spot:[-1.26,0,1.62],title:'Come on in',line:'Pick an arrow to walk over.'},
  {at:'case',till:-0.5,film:'case',name:'Cakes and pastries',spot:[-1.38,3.35,1.04],title:'Cakes and pastries',line:'Every arrow is something you can see up close.'},
  {at:'counter',till:0.5,film:'counter',name:'Rolls and danishes',spot:[-.09,3.43,1.5],title:'Rolls and danishes',line:'In the stand on the counter.'},
  {at:'deli',till:2.4,film:'deli',name:'Breads',spot:[1.6,3.5,1.04],title:'Breads',line:'Loaves on top, pound cakes underneath.'},
  {at:'fridge',till:99,film:'fridge',name:'Pies',spot:[2.9,3.4,1.72],title:'Pies',line:'Whole pies, desserts by the cup, and cannoli on the top shelf.'}];
// Shorter words for the little arrows, where the full name of a bake would not fit
export const SHORT={rose_tiers:'Sugar rose tiers',berry_heart:'Strawberry heart',drip_slice:'Strawberry drip',moon:'Moon and stars',teal_garden:'Teal flowers',ruffled_chocolate:'Chocolate rosettes',cupcakes:'Pecan pie cupcakes',cream_puff:'Cream puffs',cannoli:'Cannoli',danish:'Danishes',square:'Fudge and buckeye bars',cookie0:'Chocolate chip',cookie1:'Oatmeal',cookie2:'Snickerdoodles',cookie3:'Peanut butter',cookie4:'Raspberry thumbprints',pie0:'Peanut butter pie',pie1:'Coconut cream',pie2:'Blueberry crumb',pie3:'Dutch apple',pie4:'Cherry',pie5:'Key lime',cup0:'Chocolate cup',cup1:'Key lime cup',cup2:'Cake cup',pound0:'Lemon blueberry',pound1:'Cinnamon donut',pound2:'Orange cranberry',loaf0:'White',loaf1:'Dark rye',loaf2:'Honey wheat'};
