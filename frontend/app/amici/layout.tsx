import { meta } from "@/lib/seo";

// pagina privata: fuori dai risultati di ricerca
export const metadata = meta("amici", "/amici", { noindex: true });

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
