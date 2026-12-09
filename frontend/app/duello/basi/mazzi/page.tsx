import type { Metadata } from "next";
import MazziBasiEditor from "@/components/basi/MazziBasiEditor";
import it from "@/i18n/it.json";

export const metadata: Metadata = {
  title: it.basi.editor.titolo,
  robots: { index: false },
};

export default function MazziBasiPage() {
  return <MazziBasiEditor />;
}
