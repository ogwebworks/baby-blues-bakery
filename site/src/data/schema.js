// The bakery, described for search engines.
import { address, brand, facebook, hours, phone } from "../config";
const t = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
export const bakery = (url, image) => ({
  "@context": "https://schema.org",
  "@type": "Bakery",
  ...(url && { "@id": `${url}#bakery`, url, image }),
  name: brand.name,
  slogan: brand.tagline,
  telephone: phone.e164,
  address: { "@type": "PostalAddress", streetAddress: address.street, addressLocality: address.city, addressRegion: address.state, postalCode: address.zip, addressCountry: "US" },
  hasMap: address.map,
  openingHoursSpecification: hours.filter((d) => d.open).map((d) => ({ "@type": "OpeningHoursSpecification", dayOfWeek: d.day, opens: t(d.open[0]), closes: t(d.open[1]) })),
  sameAs: [facebook],
});
