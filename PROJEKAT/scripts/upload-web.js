import { execSync } from "node:child_process";
import { readdir, readFile } from "node:fs/promises";
import { S3Client, PutObjectCommand } from "@aws-sdk/client-s3";

const BUCKET = "ev-chargers-web-local";
const CONTENT_TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css" };

// MiniStack razume ime bucketa samo u putanji, ne u imenu hosta.
const s3 = new S3Client({ forcePathStyle: true });

for (const file of await readdir("web")) {
  const extension = file.slice(file.lastIndexOf("."));

  await s3.send(
    new PutObjectCommand({ // pravi objekat koji moze da se uploaduje u S3 bucket
      Bucket: BUCKET,
      Key: file,
      Body: await readFile(`web/${file}`),
      // bez ispravnog ContentType browser preuzme index.html umesto da ga prikaže
      ContentType: CONTENT_TYPES[extension] ?? "application/octet-stream",
    }),
  );

  console.log("Uploaded", file);
}

// Adresu API-ja uzimamo iz `npm run url`, pa skripta na kraju ispiše link koji odmah radi.
const info = execSync("npm run --silent url", { encoding: "utf-8" });
const apiId = info.match(/http:\/\/([a-z0-9]+)\.execute-api/)?.[1];
if (!apiId) throw new Error("Nisam našla ID API-ja u ispisu npm run url – da li je urađen deploy?");

console.log(`Otvori http://${BUCKET}.s3-website.localhost:4566/index.html?api=http://${apiId}.execute-api.localhost:4566`);
