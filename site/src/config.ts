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
  { href: "/custom-cakes/", label: "Custom cakes" },
  { href: "/wedding-cakes/", label: "Wedding cakes" },
  { href: "/cupcakes/", label: "Cupcakes" },
  { href: "/cheesecakes-desserts/", label: "Cheesecakes & desserts" },
  { href: "/faq/", label: "FAQ" },
];

export const towns = [
  { href: "/palatka/", label: "Palatka" },
  { href: "/east-palatka/", label: "East Palatka" },
  { href: "/interlachen/", label: "Interlachen" },
  { href: "/crescent-city/", label: "Crescent City" },
  { href: "/putnam-county/", label: "All of Putnam County" },
];

export const orderHref = "/order/";
