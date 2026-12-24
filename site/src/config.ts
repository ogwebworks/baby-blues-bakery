// One place for everything you will swap before launch.
// Set these as environment variables in your host (Netlify / Vercel / Cloudflare Pages).
const env = import.meta.env;

export const brand = {
  name: "Palatka Custom Cakes", // working name: domain not yet checked
  short: "Palatka Custom Cakes",
  region: "Palatka & Putnam County, FL",
};

// Where the order form is sent (a form service address). Until it is set the form says it is not switched on.
export const orderEndpoint = env.PUBLIC_ORDER_ENDPOINT || "";

export const phone = {
  ready: Boolean(env.PUBLIC_TRACKING_PHONE), // call buttons stay hidden until there is a real number
  display: env.PUBLIC_TRACKING_PHONE || "{{TRACKING_PHONE}}",
  href: "tel:" + (env.PUBLIC_TRACKING_PHONE_E164 || env.PUBLIC_TRACKING_PHONE || "{{TRACKING_PHONE}}").replace(/[^+\d{}A-Z_]/g, ""),
};

export const nav = [
  { href: "/#shop", label: "Walk in" },
  { href: "/#design", label: "Design a cake" },
  { href: "/#case", label: "What’s in the case" },
];

export const orderHref = "/order/";
