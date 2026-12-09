import RankedBasi from "@/components/ranked/RankedBasi";
import { meta } from "@/lib/seo";

export const metadata = meta("ranked", "/ranked", { noindex: true });

export default function RankedGiocaPage() {
  return <RankedBasi />;
}
