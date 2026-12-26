// Everything about the bakery in one place. Checked against its shop signs, case labels and Facebook page in December 2026.
const env = import.meta.env;

export const brand = {
  name: "Baby Blues Bakery",
  tagline: "The secret ingredient is love", // from the window sign
  town: "Palatka, Florida",
};

export const address = {
  street: "111 S 10th St",
  city: "Palatka",
  state: "FL",
  zip: "32177",
  map: "https://www.google.com/maps/dir/?api=1&destination=Baby+Blues+Bakery%2C+111+S+10th+St%2C+Palatka%2C+FL+32177",
};

export const phone = { display: "(904) 347-6605", href: "tel:+19043476605", e164: "+1-904-347-6605" };
export const facebook = "https://www.facebook.com/profile.php?id=61557200365413";

// From the hours sign beside the door. Sunday first; minutes after midnight, or null when closed.
export const hours: { day: string; open: [number, number] | null }[] = [
  { day: "Sunday", open: null },
  { day: "Monday", open: null },
  { day: "Tuesday", open: [450, 1020] },
  { day: "Wednesday", open: [450, 1020] },
  { day: "Thursday", open: [450, 1020] },
  { day: "Friday", open: [450, 1020] },
  { day: "Saturday", open: [480, 1020] },
];
export const clock = (m: number) => `${((Math.floor(m / 60) + 11) % 12) + 1}${m % 60 ? ":" + String(m % 60).padStart(2, "0") : ""} ${m < 720 ? "am" : "pm"}`;

// Where the order form is sent (a form service address). Until it is set, the form writes the order up to read out over the phone.
export const orderEndpoint = env.PUBLIC_ORDER_ENDPOINT || "";

export const nav = [
  { href: "/#shop", label: "Tour the shop" },
  { href: "/#design", label: "Design a cake" },
  { href: "/#case", label: "What’s in the case" },
  { href: "/#visit", label: "Visit" },
];

export const orderHref = "/order/";
