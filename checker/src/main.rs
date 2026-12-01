//! Checks an append-only proof from Nexxberry's key directory.
//!
//! Input (stdin): {"hashes": ["<root of epoch a>", ..., "<root of epoch b>"],
//!                 "proof": "<base64 protobuf AppendOnlyProof for a..b>"}
//! Prints "ok" if the directory went from epoch a to b only by adding
//! entries, never by changing or removing any; otherwise exits with an error.
//!
//! The check is done entirely by Meta's open-source `akd` library (the one
//! behind WhatsApp's key transparency, audited by NCC Group in 2023), with
//! the same settings WhatsApp uses.
use std::io::Read;

use akd::proto::specs::types as pb;
use base64::engine::general_purpose::STANDARD as B64;
use base64::Engine;
use protobuf::Message;

type Config = akd::WhatsAppV1Configuration;

async fn check() -> Result<(), String> {
    let mut input = String::new();
    std::io::stdin().read_to_string(&mut input).map_err(|e| e.to_string())?;
    let req: serde_json::Value = serde_json::from_str(&input).map_err(|e| e.to_string())?;
    let hashes: Vec<[u8; 32]> = req["hashes"]
        .as_array()
        .ok_or("missing hashes")?
        .iter()
        .map(|h| hex::decode(h.as_str().unwrap_or_default()).ok().and_then(|b| b.try_into().ok()).ok_or("bad hash"))
        .collect::<Result<_, _>>()?;
    let bytes = B64.decode(req["proof"].as_str().ok_or("missing proof")?).map_err(|e| e.to_string())?;
    let proof = pb::AppendOnlyProof::parse_from_bytes(&bytes).map_err(|e| e.to_string())?;
    let proof = akd::AppendOnlyProof::try_from(&proof).map_err(|e| e.to_string())?;
    akd::auditor::audit_verify::<Config>(hashes, proof).await.map_err(|e| e.to_string())
}

#[tokio::main]
async fn main() {
    match check().await {
        Ok(()) => println!("ok"),
        Err(err) => {
            eprintln!("append-only check failed: {err}");
            std::process::exit(1);
        }
    }
}
