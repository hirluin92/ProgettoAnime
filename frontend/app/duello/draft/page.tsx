import DuelloGame from "@/components/duello/DuelloGame";
import Guida from "@/components/Guida";
import { meta } from "@/lib/seo";

export const metadata = meta("duello", "/duello/draft");

export default function DraftPage() {
  return (
    <>
      <DuelloGame />
      <Guida chiave="duello" />
    </>
  );
}
