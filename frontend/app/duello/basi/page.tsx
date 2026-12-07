import type { Metadata } from "next";
import BasiGame from "@/components/basi/BasiGame";
import it from "@/i18n/it.json";

export const metadata: Metadata = {
  title: it.basi.titolo,
  description: it.basi.sottotitolo,
  robots: { index: false },
};

export default function BasiPage() {
  return <BasiGame />;
}
