import ScalaBasi from "@/components/basi/ScalaBasi";
import Guida from "@/components/Guida";
import { meta } from "@/lib/seo";

export const metadata = meta("scala", "/scala");

export default function ScalaPage() {
  return (
    <>
      <ScalaBasi />
      <Guida chiave="scala" />
    </>
  );
}
