#![forbid(unsafe_code)]

use std::collections::BTreeMap;

use crate::json::JsonValue;

pub mod json {
    use std::collections::BTreeMap;

    #[derive(Debug, Clone, PartialEq)]
    pub enum JsonValue {
        Null,
        Bool(bool),
        Int(i64),
        Float(f64),
        Str(String),
        Array(Vec<JsonValue>),
        Object(BTreeMap<String, JsonValue>),
    }

    impl JsonValue {
        pub fn as_str(&self) -> Option<&str> {
            match self {
                JsonValue::Str(s) => Some(s.as_str()),
                _ => None,
            }
        }

        pub fn as_bool(&self) -> Option<bool> {
            match self {
                JsonValue::Bool(b) => Some(*b),
                _ => None,
            }
        }

        pub fn as_f64(&self) -> Option<f64> {
            match self {
                JsonValue::Float(f) => Some(*f),
                JsonValue::Int(i) => Some(*i as f64),
                _ => None,
            }
        }

        pub fn as_i64(&self) -> Option<i64> {
            match self {
                JsonValue::Int(i) => Some(*i),
                JsonValue::Float(f) if f.is_finite() && f.fract() == 0.0 => Some(*f as i64),
                _ => None,
            }
        }

        pub fn as_array(&self) -> Option<&[JsonValue]> {
            match self {
                JsonValue::Array(a) => Some(a.as_slice()),
                _ => None,
            }
        }

        pub fn as_object(&self) -> Option<&BTreeMap<String, JsonValue>> {
            match self {
                JsonValue::Object(m) => Some(m),
                _ => None,
            }
        }

        pub fn to_json_string(&self) -> String {
            let mut out = String::new();
            self.write_json(&mut out);
            out
        }

        fn write_json(&self, out: &mut String) {
            match self {
                JsonValue::Null => out.push_str("null"),
                JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
                JsonValue::Int(i) => out.push_str(&format!("{i}")),
                JsonValue::Float(n) => {
                    if !n.is_finite() {
                        out.push_str("null");
                    } else if *n == 0.0 {
                        out.push_str("0.0");
                    } else {
                        let s = format!("{n}");
                        out.push_str(&s);
                        if !s.contains('.') && !s.contains('e') && !s.contains('E') {
                            out.push_str(".0");
                        }
                    }
                }
                JsonValue::Str(s) => write_escaped_str(s, out),
                JsonValue::Array(arr) => {
                    out.push('[');
                    for (i, item) in arr.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        item.write_json(out);
                    }
                    out.push(']');
                }
                JsonValue::Object(map) => {
                    out.push('{');
                    for (i, (k, v)) in map.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        write_escaped_str(k, out);
                        out.push(':');
                        v.write_json(out);
                    }
                    out.push('}');
                }
            }
        }
    }

    fn write_escaped_str(s: &str, out: &mut String) {
        out.push('"');
        for ch in s.chars() {
            match ch {
                '"' => out.push_str("\\\""),
                '\\' => out.push_str("\\\\"),
                '\x08' => out.push_str("\\b"),
                '\x0c' => out.push_str("\\f"),
                '\n' => out.push_str("\\n"),
                '\r' => out.push_str("\\r"),
                '\t' => out.push_str("\\t"),
                c if (c as u32) < 0x20 => {
                    out.push_str(&format!("\\u{:04x}", c as u32));
                }
                c => out.push(c),
            }
        }
        out.push('"');
    }

    pub fn parse_json(input: &str) -> Result<JsonValue, String> {
        let mut parser = Parser {
            bytes: input.as_bytes(),
            pos: 0,
        };
        let val = parser.parse_value()?;
        parser.skip_ws();
        if parser.pos != parser.bytes.len() {
            return Err("Trailing characters after JSON value".to_string());
        }
        Ok(val)
    }

    struct Parser<'a> {
        bytes: &'a [u8],
        pos: usize,
    }

    impl<'a> Parser<'a> {
        fn skip_ws(&mut self) {
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_whitespace() {
                self.pos += 1;
            }
        }

        fn peek(&self) -> Option<u8> {
            self.bytes.get(self.pos).copied()
        }

        fn parse_value(&mut self) -> Result<JsonValue, String> {
            self.skip_ws();
            match self.peek() {
                Some(b'n') => self.parse_null(),
                Some(b't') | Some(b'f') => self.parse_bool(),
                Some(b'"') => self.parse_string().map(JsonValue::Str),
                Some(b'[') => self.parse_array(),
                Some(b'{') => self.parse_object(),
                Some(b'-') | Some(b'0'..=b'9') => self.parse_number(),
                _ => Err("Unexpected token in JSON".to_string()),
            }
        }

        fn parse_null(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"null") {
                self.pos += 4;
                Ok(JsonValue::Null)
            } else {
                Err("Invalid null".to_string())
            }
        }

        fn parse_bool(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"true") {
                self.pos += 4;
                Ok(JsonValue::Bool(true))
            } else if self.bytes[self.pos..].starts_with(b"false") {
                self.pos += 5;
                Ok(JsonValue::Bool(false))
            } else {
                Err("Invalid bool".to_string())
            }
        }

        fn parse_number(&mut self) -> Result<JsonValue, String> {
            let start = self.pos;
            if self.peek() == Some(b'-') {
                self.pos += 1;
            }
            let mut is_float = false;
            while let Some(b) = self.peek() {
                if b.is_ascii_digit() {
                    self.pos += 1;
                } else if matches!(b, b'.' | b'e' | b'E') {
                    is_float = true;
                    self.pos += 1;
                } else if matches!(b, b'+' | b'-') && self.pos > start {
                    let prev = self.bytes[self.pos - 1];
                    if matches!(prev, b'e' | b'E') {
                        self.pos += 1;
                    } else {
                        break;
                    }
                } else {
                    break;
                }
            }
            let s = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|e| e.to_string())?;
            if !is_float {
                if let Ok(i) = s.parse::<i64>() {
                    return Ok(JsonValue::Int(i));
                }
            }
            let n: f64 = s.parse().map_err(|_| format!("Invalid number: {s}"))?;
            if !n.is_finite() {
                return Err(format!("Non-finite number: {s}"));
            }
            Ok(JsonValue::Float(n))
        }

        fn read_hex4(&mut self) -> Result<u16, String> {
            if self.pos + 4 > self.bytes.len() {
                return Err("Invalid \\u escape".to_string());
            }
            let hex = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4])
                .map_err(|e| e.to_string())?;
            let code = u16::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
            self.pos += 4;
            Ok(code)
        }

        fn parse_string(&mut self) -> Result<String, String> {
            if self.peek() != Some(b'"') {
                return Err("Expected '\"'".to_string());
            }
            self.pos += 1;
            let mut out = String::new();
            while self.pos < self.bytes.len() {
                let b = self.bytes[self.pos];
                self.pos += 1;
                if b == b'"' {
                    return Ok(out);
                }
                if b == b'\\' {
                    if self.pos >= self.bytes.len() {
                        return Err("Unterminated escape".to_string());
                    }
                    let esc = self.bytes[self.pos];
                    self.pos += 1;
                    match esc {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\x08'),
                        b'f' => out.push('\x0c'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => {
                            let code = self.read_hex4()?;
                            if (0xD800..=0xDBFF).contains(&code) {
                                if self.bytes[self.pos..].starts_with(b"\\u") {
                                    self.pos += 2;
                                    let low = self.read_hex4()?;
                                    if !(0xDC00..=0xDFFF).contains(&low) {
                                        return Err("Invalid UTF-16 surrogate pair".to_string());
                                    }
                                    let combined = 0x10000
                                        + (((code as u32 - 0xD800) << 10)
                                            | (low as u32 - 0xDC00));
                                    let ch = char::from_u32(combined)
                                        .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                    out.push(ch);
                                } else {
                                    return Err("Unpaired high surrogate".to_string());
                                }
                            } else {
                                let ch = char::from_u32(code as u32)
                                    .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                out.push(ch);
                            }
                        }
                        _ => return Err("Unsupported escape".to_string()),
                    }
                } else {
                    let start = self.pos - 1;
                    while self.pos < self.bytes.len() && self.bytes[self.pos] >= 0x80 {
                        self.pos += 1;
                    }
                    let slice = std::str::from_utf8(&self.bytes[start..self.pos])
                        .map_err(|e| e.to_string())?;
                    out.push_str(slice);
                }
            }
            Err("Unterminated string".to_string())
        }

        fn parse_array(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut items = Vec::new();
            self.skip_ws();
            if self.peek() == Some(b']') {
                self.pos += 1;
                return Ok(JsonValue::Array(items));
            }
            loop {
                items.push(self.parse_value()?);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b']') => {
                        self.pos += 1;
                        return Ok(JsonValue::Array(items));
                    }
                    _ => return Err("Expected ',' or ']'".to_string()),
                }
            }
        }

        fn parse_object(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut map = BTreeMap::new();
            self.skip_ws();
            if self.peek() == Some(b'}') {
                self.pos += 1;
                return Ok(JsonValue::Object(map));
            }
            loop {
                self.skip_ws();
                let key = self.parse_string()?;
                self.skip_ws();
                if self.peek() != Some(b':') {
                    return Err("Expected ':'".to_string());
                }
                self.pos += 1;
                let val = self.parse_value()?;
                map.insert(key, val);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b'}') => {
                        self.pos += 1;
                        return Ok(JsonValue::Object(map));
                    }
                    _ => return Err("Expected ',' or '}'".to_string()),
                }
            }
        }
    }
}

fn round4(v: f64) -> f64 {
    (v * 10000.0).round() / 10000.0
}

pub mod text_ir {
    use std::collections::{BTreeMap, BTreeSet};

    pub fn tokenize_words(text: &str) -> Vec<String> {
        let mut tokens = Vec::new();
        let mut cur = String::new();
        for ch in text.chars() {
            if ch.is_ascii_alphanumeric() {
                cur.push(ch.to_ascii_lowercase());
            } else if !cur.is_empty() {
                tokens.push(std::mem::take(&mut cur));
            }
        }
        if !cur.is_empty() {
            tokens.push(cur);
        }
        tokens
    }

    pub fn trigram_tf(text: &str) -> BTreeMap<String, f64> {
        let norm: String = text
            .chars()
            .map(|c| if c.is_ascii_whitespace() { ' ' } else { c.to_ascii_lowercase() })
            .collect();
        let chars: Vec<char> = norm.chars().collect();
        let mut counts: BTreeMap<String, f64> = BTreeMap::new();
        if chars.len() < 3 {
            return counts;
        }
        for w in chars.windows(3) {
            let tri: String = w.iter().collect();
            *counts.entry(tri).or_insert(0.0) += 1.0;
        }
        counts
    }

    pub fn cosine_sim(a: &BTreeMap<String, f64>, b: &BTreeMap<String, f64>) -> f64 {
        if a.is_empty() || b.is_empty() {
            return 0.0;
        }
        let mut dot = 0.0_f64;
        for (k, &va) in a {
            if let Some(&vb) = b.get(k) {
                dot += va * vb;
            }
        }
        let na = a.values().map(|&v| v * v).sum::<f64>().sqrt();
        let nb = b.values().map(|&v| v * v).sum::<f64>().sqrt();
        if na <= 1e-12 || nb <= 1e-12 {
            0.0
        } else {
            dot / (na * nb)
        }
    }

    pub fn bm25_scores(docs: &[Vec<String>], query_tokens: &[String]) -> Vec<f64> {
        let n = docs.len() as f64;
        if docs.is_empty() || query_tokens.is_empty() {
            return vec![0.0; docs.len()];
        }
        let avg_dl = docs.iter().map(|d| d.len() as f64).sum::<f64>() / n;
        let avg_dl = if avg_dl <= 1e-9 { 1.0 } else { avg_dl };

        let mut unique_q: Vec<String> = Vec::new();
        let mut seen_q: BTreeSet<String> = BTreeSet::new();
        for q in query_tokens {
            if seen_q.insert(q.clone()) {
                unique_q.push(q.clone());
            }
        }

        let mut df: BTreeMap<String, usize> = BTreeMap::new();
        for doc in docs {
            let doc_set: BTreeSet<&str> = doc.iter().map(String::as_str).collect();
            for q in &unique_q {
                if doc_set.contains(q.as_str()) {
                    *df.entry(q.clone()).or_insert(0) += 1;
                }
            }
        }

        let k1 = 1.5_f64;
        let b = 0.75_f64;
        let mut scores = Vec::with_capacity(docs.len());

        for doc in docs {
            let dl = doc.len() as f64;
            let mut tf_map: BTreeMap<&str, f64> = BTreeMap::new();
            for tok in doc {
                *tf_map.entry(tok.as_str()).or_insert(0.0) += 1.0;
            }
            let mut score = 0.0_f64;
            for q in &unique_q {
                let tf = tf_map.get(q.as_str()).copied().unwrap_or(0.0);
                if tf <= 0.0 {
                    continue;
                }
                let doc_freq = df.get(q).copied().unwrap_or(0) as f64;
                let idf = ((n - doc_freq + 0.5) / (doc_freq + 0.5) + 1.0).ln();
                let num = tf * (k1 + 1.0);
                let den = tf + k1 * (1.0 - b + b * (dl / avg_dl));
                score += idf * (num / den);
            }
            scores.push(score);
        }
        scores
    }
}

pub mod stream_sieve {
    use std::collections::BTreeMap;

    use super::round4;
    use super::text_ir::{bm25_scores, cosine_sim, tokenize_words, trigram_tf};
    use crate::json::JsonValue;

    pub fn handle_filter_stream_by_exemplars(payload: &BTreeMap<String, JsonValue>) -> Result<JsonValue, String> {
        let raw_ex = payload
            .get("exemplars")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'exemplars' array".to_string())?;
        let raw_cand = payload
            .get("candidates")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'candidates' array".to_string())?;
        let min_score = payload
            .get("min_score")
            .and_then(|v| v.as_f64())
            .unwrap_or(0.15);

        let exemplar_joined: String = raw_ex
            .iter()
            .filter_map(|v| v.as_str())
            .collect::<Vec<_>>()
            .join(" ");
        let query_tokens = tokenize_words(&exemplar_joined);
        let ex_tri = trigram_tf(&exemplar_joined);

        struct Cand {
            item_id: String,
            text: String,
        }

        let mut cands: Vec<Cand> = Vec::with_capacity(raw_cand.len());
        let mut doc_tokens: Vec<Vec<String>> = Vec::with_capacity(raw_cand.len());

        for (idx, item) in raw_cand.iter().enumerate() {
            let (iid, txt) = if let Some(obj) = item.as_object() {
                let id = obj
                    .get("item_id")
                    .and_then(|v| v.as_str())
                    .map(|s| s.trim().to_string())
                    .filter(|s| !s.is_empty())
                    .unwrap_or_else(|| format!("item-{idx}"));
                let t = obj
                    .get("text")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                (id, t)
            } else if let Some(s) = item.as_str() {
                (format!("item-{idx}"), s.trim().to_string())
            } else {
                return Err(format!("Candidate at index {idx} must be string or object"));
            };
            doc_tokens.push(tokenize_words(&txt));
            cands.push(Cand { item_id: iid, text: txt });
        }

        let bm25_raw = bm25_scores(&doc_tokens, &query_tokens);

        struct Hit {
            item_id: String,
            score: f64,
            bm25_norm: f64,
            trigram_cos: f64,
        }

        let mut accepted: Vec<Hit> = Vec::new();
        let mut rejected_ids: Vec<JsonValue> = Vec::new();

        for (i, c) in cands.iter().enumerate() {
            let b_raw = bm25_raw[i];
            let b_norm = if b_raw > 0.0 { b_raw / (b_raw + 1.0) } else { 0.0 };
            let c_tri = trigram_tf(&c.text);
            let cos = cosine_sim(&ex_tri, &c_tri);
            let score = round4(0.5 * b_norm + 0.5 * cos);

            if score >= min_score {
                accepted.push(Hit {
                    item_id: c.item_id.clone(),
                    score,
                    bm25_norm: round4(b_norm),
                    trigram_cos: round4(cos),
                });
            } else {
                rejected_ids.push(JsonValue::Str(c.item_id.clone()));
            }
        }

        accepted.sort_by(|a, b| {
            b.score
                .total_cmp(&a.score)
                .then_with(|| a.item_id.cmp(&b.item_id))
        });

        let accepted_json: Vec<JsonValue> = accepted
            .into_iter()
            .map(|h| {
                let mut m = BTreeMap::new();
                m.insert("item_id".to_string(), JsonValue::Str(h.item_id));
                m.insert("score".to_string(), JsonValue::Float(h.score));
                m.insert("bm25_norm".to_string(), JsonValue::Float(h.bm25_norm));
                m.insert("trigram_cos".to_string(), JsonValue::Float(h.trigram_cos));
                JsonValue::Object(m)
            })
            .collect();

        let total = cands.len();
        let acc_cnt = accepted_json.len();
        let rej_cnt = rejected_ids.len();
        let rej_rate = if total == 0 {
            0.0
        } else {
            round4(rej_cnt as f64 / total as f64)
        };
        let status = if acc_cnt > 0 { "filtered" } else { "empty" };

        let mut res = BTreeMap::new();
        res.insert("total_candidates".to_string(), JsonValue::Int(total as i64));
        res.insert("accepted_count".to_string(), JsonValue::Int(acc_cnt as i64));
        res.insert("rejected_count".to_string(), JsonValue::Int(rej_cnt as i64));
        res.insert("rejection_rate".to_string(), JsonValue::Float(rej_rate));
        res.insert("accepted".to_string(), JsonValue::Array(accepted_json));
        res.insert("rejected_ids".to_string(), JsonValue::Array(rejected_ids));
        res.insert("status".to_string(), JsonValue::Str(status.to_string()));
        Ok(JsonValue::Object(res))
    }
}

pub mod vault_search {
    use std::collections::BTreeMap;

    use super::round4;
    use super::text_ir::{bm25_scores, tokenize_words};
    use crate::json::JsonValue;

    fn extract_snippet(content: &str, query_tokens: &[String]) -> String {
        let lower = content.to_lowercase();
        let mut best_pos: Option<usize> = None;
        let mut matched_len: usize = 0;
        for q in query_tokens {
            if let Some(pos) = lower.find(q.as_str()) {
                if best_pos.map(|bp| pos < bp).unwrap_or(true) {
                    best_pos = Some(pos);
                    matched_len = q.len();
                }
            }
        }
        let Some(pos) = best_pos else {
            return content.chars().take(120).collect();
        };
        let start = pos.saturating_sub(30);
        let start = content.floor_char_boundary(start);
        let end = (pos + matched_len + 60).min(content.len());
        let end = content.ceil_char_boundary(end);
        let before = &content[start..pos];
        let hit = &content[pos..(pos + matched_len).min(content.len())];
        let after = &content[(pos + matched_len).min(content.len())..end];
        format!("{before}<<{hit}>>{after}").trim().to_string()
    }

    pub fn handle_search_prometheus_vault(payload: &BTreeMap<String, JsonValue>) -> Result<JsonValue, String> {
        let raw_docs = payload
            .get("documents")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'documents' array".to_string())?;
        let query = payload
            .get("query")
            .and_then(|v| v.as_str())
            .ok_or_else(|| "Missing 'query' string".to_string())?;
        let top_k = payload
            .get("top_k")
            .and_then(|v| v.as_i64())
            .unwrap_or(5)
            .max(1) as usize;

        let q_tokens = tokenize_words(query);

        struct Doc {
            doc_id: String,
            content: String,
        }

        let mut docs: Vec<Doc> = Vec::with_capacity(raw_docs.len());
        let mut doc_tokens: Vec<Vec<String>> = Vec::with_capacity(raw_docs.len());

        for (idx, item) in raw_docs.iter().enumerate() {
            let obj = item
                .as_object()
                .ok_or_else(|| format!("Document at index {idx} must be an object"))?;
            let did = obj
                .get("doc_id")
                .and_then(|v| v.as_str())
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty())
                .unwrap_or_else(|| format!("doc-{idx}"));
            let content = obj
                .get("content")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .to_string();
            doc_tokens.push(tokenize_words(&content));
            docs.push(Doc { doc_id: did, content });
        }

        let scores = bm25_scores(&doc_tokens, &q_tokens);

        struct Hit {
            doc_id: String,
            score: f64,
            snippet: String,
        }

        let mut hits: Vec<Hit> = Vec::new();
        for (i, d) in docs.iter().enumerate() {
            if scores[i] > 0.0 {
                hits.push(Hit {
                    doc_id: d.doc_id.clone(),
                    score: round4(scores[i]),
                    snippet: extract_snippet(&d.content, &q_tokens),
                });
            }
        }
        hits.sort_by(|a, b| {
            b.score
                .total_cmp(&a.score)
                .then_with(|| a.doc_id.cmp(&b.doc_id))
        });
        hits.truncate(top_k);

        let hits_json: Vec<JsonValue> = hits
            .into_iter()
            .map(|h| {
                let mut m = BTreeMap::new();
                m.insert("doc_id".to_string(), JsonValue::Str(h.doc_id));
                m.insert("score".to_string(), JsonValue::Float(h.score));
                m.insert("snippet".to_string(), JsonValue::Str(h.snippet));
                JsonValue::Object(m)
            })
            .collect();

        let mut res = BTreeMap::new();
        res.insert("query".to_string(), JsonValue::Str(query.to_string()));
        res.insert("total_docs".to_string(), JsonValue::Int(docs.len() as i64));
        res.insert("hit_count".to_string(), JsonValue::Int(hits_json.len() as i64));
        res.insert("hits".to_string(), JsonValue::Array(hits_json));
        Ok(JsonValue::Object(res))
    }
}

pub mod doppelganger {
    use std::collections::BTreeMap;

    use super::round4;
    use super::text_ir::{cosine_sim, trigram_tf};
    use crate::json::JsonValue;

    pub fn handle_resurface_doppelganger(payload: &BTreeMap<String, JsonValue>) -> Result<JsonValue, String> {
        let raw_notes = payload
            .get("notes")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'notes' array".to_string())?;
        let context_text = payload
            .get("context_text")
            .and_then(|v| v.as_str())
            .ok_or_else(|| "Missing 'context_text' string".to_string())?;
        let min_age_days = payload
            .get("min_age_days")
            .and_then(|v| v.as_f64())
            .unwrap_or(30.0)
            .max(0.0);
        let top_k = payload
            .get("top_k")
            .and_then(|v| v.as_i64())
            .unwrap_or(3)
            .max(1) as usize;

        let ctx_tri = trigram_tf(context_text);

        struct Hit {
            note_id: String,
            age_days: f64,
            similarity: f64,
            resurface_score: f64,
        }

        let mut eligible_count: i64 = 0;
        let mut hits: Vec<Hit> = Vec::new();

        for (idx, item) in raw_notes.iter().enumerate() {
            let obj = item
                .as_object()
                .ok_or_else(|| format!("Note at index {idx} must be an object"))?;
            let nid = obj
                .get("note_id")
                .and_then(|v| v.as_str())
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty())
                .unwrap_or_else(|| format!("note-{idx}"));
            let content = obj
                .get("content")
                .and_then(|v| v.as_str())
                .unwrap_or("");
            let age_days = obj
                .get("age_days")
                .and_then(|v| v.as_f64())
                .unwrap_or(0.0)
                .max(0.0);

            if age_days < min_age_days {
                continue;
            }
            eligible_count += 1;
            let n_tri = trigram_tf(content);
            let sim = cosine_sim(&ctx_tri, &n_tri);
            let age_weight = (1.0 + (1.0 + age_days / 30.0).log10()).min(2.0);
            let score = round4(sim * age_weight);
            if score > 0.0 {
                hits.push(Hit {
                    note_id: nid,
                    age_days: round4(age_days),
                    similarity: round4(sim),
                    resurface_score: score,
                });
            }
        }

        hits.sort_by(|a, b| {
            b.resurface_score
                .total_cmp(&a.resurface_score)
                .then_with(|| a.note_id.cmp(&b.note_id))
        });
        hits.truncate(top_k);

        let resurfaced_json: Vec<JsonValue> = hits
            .into_iter()
            .map(|h| {
                let mut m = BTreeMap::new();
                m.insert("note_id".to_string(), JsonValue::Str(h.note_id));
                m.insert("age_days".to_string(), JsonValue::Float(h.age_days));
                m.insert("similarity".to_string(), JsonValue::Float(h.similarity));
                m.insert("resurface_score".to_string(), JsonValue::Float(h.resurface_score));
                JsonValue::Object(m)
            })
            .collect();

        let mut res = BTreeMap::new();
        res.insert("eligible_count".to_string(), JsonValue::Int(eligible_count));
        res.insert("resurfaced_count".to_string(), JsonValue::Int(resurfaced_json.len() as i64));
        res.insert("resurfaced".to_string(), JsonValue::Array(resurfaced_json));
        Ok(JsonValue::Object(res))
    }
}

pub fn ok_response(result: JsonValue) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(true));
    map.insert("result".to_string(), result);
    JsonValue::Object(map)
}

pub fn err_response(msg: &str) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(false));
    map.insert("error".to_string(), JsonValue::Str(msg.to_string()));
    JsonValue::Object(map)
}

pub fn dispatch_request(req: &JsonValue) -> JsonValue {
    let Some(obj) = req.as_object() else {
        return err_response("Request must be a JSON object");
    };
    let Some(op) = obj.get("op").and_then(|v| v.as_str()) else {
        return err_response("Missing string field 'op'");
    };
    let empty = BTreeMap::new();
    let payload = obj
        .get("payload")
        .and_then(|v| v.as_object())
        .unwrap_or(&empty);

    match op {
        "ping" => {
            let mut res = BTreeMap::new();
            res.insert(
                "worker".to_string(),
                JsonValue::Str("curator-sieve-worker".to_string()),
            );
            res.insert(
                "version".to_string(),
                JsonValue::Str(env!("CARGO_PKG_VERSION").to_string()),
            );
            res.insert("forbid_unsafe".to_string(), JsonValue::Bool(true));
            ok_response(JsonValue::Object(res))
        }
        "filter_stream_by_exemplars" => {
            match stream_sieve::handle_filter_stream_by_exemplars(payload) {
                Ok(val) => ok_response(val),
                Err(e) => err_response(&e),
            }
        }
        "search_prometheus_vault" => {
            match vault_search::handle_search_prometheus_vault(payload) {
                Ok(val) => ok_response(val),
                Err(e) => err_response(&e),
            }
        }
        "resurface_doppelganger" => {
            match doppelganger::handle_resurface_doppelganger(payload) {
                Ok(val) => ok_response(val),
                Err(e) => err_response(&e),
            }
        }
        _ => err_response(&format!("Unknown op '{op}'")),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_filter_stream_by_exemplars() {
        let req = json::parse_json(
            r#"{"op":"filter_stream_by_exemplars","payload":{"exemplars":["Pure Safe Rust zero dependency systems architecture"],"candidates":[{"item_id":"c1","text":"Pure Safe Rust systems architecture guide"},{"item_id":"c2","text":"Buy cheap sunglasses today"}],"min_score":0.15}}"#,
        )
        .unwrap();
        let resp = dispatch_request(&req);
        let res = resp.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res.get("accepted_count").and_then(|v| v.as_i64()), Some(1));
        assert_eq!(res.get("rejected_count").and_then(|v| v.as_i64()), Some(1));
    }

    #[test]
    fn test_search_prometheus_vault() {
        let req = json::parse_json(
            r#"{"op":"search_prometheus_vault","payload":{"documents":[{"doc_id":"d1","content":"Rust memory safety without raw pointers"},{"doc_id":"d2","content":"Cooking pasta recipe"}],"query":"Rust safety"}}"#,
        )
        .unwrap();
        let resp = dispatch_request(&req);
        let res = resp.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res.get("hit_count").and_then(|v| v.as_i64()), Some(1));
    }

    #[test]
    fn test_resurface_doppelganger() {
        let req = json::parse_json(
            r#"{"op":"resurface_doppelganger","payload":{"notes":[{"note_id":"n1","content":"BM25 ranking and trigram similarity notes","age_days":90.0},{"note_id":"n2","content":"BM25 ranking today","age_days":5.0}],"context_text":"BM25 trigram similarity","min_age_days":30.0}}"#,
        )
        .unwrap();
        let resp = dispatch_request(&req);
        let res = resp.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res.get("eligible_count").and_then(|v| v.as_i64()), Some(1));
        assert_eq!(res.get("resurfaced_count").and_then(|v| v.as_i64()), Some(1));
    }
}
