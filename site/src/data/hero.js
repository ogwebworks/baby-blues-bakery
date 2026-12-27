// The opening of the page: what is shown, and when. Times are in seconds; after LOOP it starts again.
export const DOOR = 4, INSIDE = 4.7, CAKE = [10.3, 13, 15.7], BACK = 18.4, LOOP = 19.4;
/** Where to go in the loop to look at one of them straight away, and the moment that is best as a still picture */
export const SCENES = [["Outside", 0, 0], ["Inside", 6.3, 7.4], ["Cakes", 11.3, 12]];
// The storefront picture (blender/walk/hero.py): how wide it is for its height, and where things are in it, as shares of its width and height
export const FRONT = { shape: 1.5, roof: 0.2065, walk: 0.702, door: [0.34792, 0.39219, 0.06875, 0.23385] }; // door: left, top, width, height
// `reel`: which part of the film of turning cakes shows it. The words are what the menu calls them.
// w, x, y: how large each cake stands on a wide screen and where, so that its name can still be read
export const CAKES = [
  { id: "drip_slice", a: "Strawberry", b: "drip", field: "#ffb3c7", size: 13.4, w: 0.88, x: 1, y: 0.615 },
  { id: "rose_tiers", a: "Sugar", b: "roses", field: "#7fd0dc", size: 17, w: 1.06, x: 8, y: 0.53 },
  { id: "moon", a: "To the moon", b: "and back", field: "#ffcb47", size: 12.4, w: 1.2, x: 0, y: 0.56 },
];
export const REEL = 2.7; // seconds of film for each cake
