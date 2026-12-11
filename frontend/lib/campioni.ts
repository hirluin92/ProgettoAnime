/**
 * I campioni del Duello a basi (due per mazzo pronto): sono carte leggendarie qualunque voto
 * abbiano. La lista vera sta nel server (`CAMPIONI_BASI`); una prova del server controlla che
 * questa sia uguale.
 */
export const CAMPIONI: ReadonlySet<string> = new Set([
  "monkey-d-luffy",
  "roronoa-zoro",
  "naruto-uzumaki",
  "sasuke-uchiha",
  "son-goku",
  "vegeta",
  "tanjiro-kamado",
  "zenitsu-agatsuma",
]);
