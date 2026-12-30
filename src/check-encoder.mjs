// Used by an isolated Node process only. The plugin never imports private lab code.
import {createHash} from "node:crypto";
import {readFileSync, realpathSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";

export async function verifiedEncoder(root) {
  process.chdir(realpathSync(root));
  const wanted = new Set(["model_qint8_arm64.onnx", "vocab.txt", "selective/encoder.mjs"]);
  for (const name of ["readings.sha256", "daily-model.sha256"]) {
    const lines = readFileSync(new URL(name, import.meta.url), "utf8").trim().split("\n");
    for (const line of lines) {
      const [digest, path] = line.split("  ");
      if (!wanted.has(path)) continue;
      if (realpathSync(path) !== resolve(path) ||
          createHash("sha256").update(readFileSync(path)).digest("hex") !== digest)
        throw Error("Phone check encoder mismatch");
      wanted.delete(path);
    }
  }
  if (wanted.size) throw Error("Incomplete encoder manifest");
  const {init} = await import(pathToFileURL(resolve("selective/encoder.mjs")).href);
  return init("model_qint8_arm64.onnx");
}
