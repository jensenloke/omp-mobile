// Reuse the same frozen, quantized MiniLM as the on-device suggestion process.
import {verifiedEncoder} from "../../src/check-encoder.mjs";
import {readFileSync} from "node:fs";
const texts = JSON.parse(readFileSync(0, "utf8"));
const embed = await verifiedEncoder(process.argv[2]);
for (const text of texts) {
  const vector = await embed(text);
  if (!vector || vector.length !== 384 || !vector.every(Number.isFinite)) throw Error("Encoding failed");
  console.log(JSON.stringify([...vector]));
}
