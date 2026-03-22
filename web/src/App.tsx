import { useCallback, useEffect, useRef, useState } from "react";

const apiBase = import.meta.env.VITE_API_URL?.replace(/\/$/, "") || "";
const apiKey = import.meta.env.VITE_API_KEY || "";

type Job = Record<string, unknown>;

export default function App() {
  const [baseUrl, setBaseUrl] = useState(apiBase);
  const [key, setKey] = useState(apiKey);
  const [file, setFile] = useState<File | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [log, setLog] = useState<string[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const pushLog = (m: string) => setLog((l) => [...l.slice(-40), m]);

  const headers = useCallback(() => {
    const h: Record<string, string> = { Accept: "application/json" };
    if (key.trim()) h["x-api-key"] = key.trim();
    return h;
  }, [key]);

  const fetchJob = useCallback(
    async (id: string) => {
      const r = await fetch(`${baseUrl.replace(/\/$/, "")}/jobs/${id}`, {
        headers: headers(),
      });
      if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
      const j = await r.json();
      setJob(j.job as Job);
      return j.job as Job;
    },
    [baseUrl, headers],
  );

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  const stopPoll = () => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  };

  const startPoll = (id: string) => {
    stopPoll();
    pollRef.current = setInterval(async () => {
      try {
        const j = await fetchJob(id);
        const st = String(j.status || "");
        pushLog(`poll: ${st}`);
        if (st === "COMPLETE" || st === "FAILED") stopPoll();
      } catch (e) {
        pushLog(`poll error: ${String(e)}`);
      }
    }, 3000);
  };

  const onRun = async () => {
    setErr(null);
    setBusy(true);
    setJob(null);
    stopPoll();
    try {
      if (!baseUrl.trim()) throw new Error("Set API base URL (deployed HttpApi URL).");
      if (!file) throw new Error("Choose a file.");

      pushLog("POST /jobs …");
      const cr = await fetch(`${baseUrl.replace(/\/$/, "")}/jobs`, {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify({ filename: file.name }),
      });
      if (!cr.ok) throw new Error(`${cr.status} ${await cr.text()}`);
      const created = await cr.json();
      const id = created.jobId as string;
      const uploadUrl = created.uploadUrl as string;
      setJobId(id);
      pushLog(`job ${id} — PUT upload …`);

      // Omit Content-Type unless it was included in the presigned Params (breaks SigV4).
      const put = await fetch(uploadUrl, { method: "PUT", body: file });
      if (!put.ok) throw new Error(`S3 PUT ${put.status}`);

      pushLog("upload ok — polling job …");
      await fetchJob(id);
      startPoll(id);
    } catch (e) {
      setErr(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="layout">
      <h1>Intelligent document + PII pipeline</h1>
      <p className="sub">
        Demo UI: create job → presigned PUT → S3 triggers Textract → Comprehend PII → DynamoDB audit.
      </p>

      <div className="card">
        <label htmlFor="api">HTTP API base URL</label>
        <input
          id="api"
          type="url"
          placeholder="https://xxxx.execute-api.eu-west-2.amazonaws.com"
          value={baseUrl}
          onChange={(e) => setBaseUrl(e.target.value)}
        />
        <label htmlFor="apk" style={{ marginTop: "0.75rem" }}>
          x-api-key (optional)
        </label>
        <input id="apk" type="text" value={key} onChange={(e) => setKey(e.target.value)} />
      </div>

      <div className="card">
        <label htmlFor="f">Document (PDF / image)</label>
        <input id="f" type="file" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        <div className="row">
          <button type="button" disabled={busy} onClick={() => void onRun()}>
            {busy ? "Working…" : "Upload & process"}
          </button>
          {jobId ? <span className="status">{String(job?.status || "…")}</span> : null}
        </div>
        {err ? <div className="err">{err}</div> : null}
      </div>

      {job ? (
        <div className="card">
          <strong>Job audit (DynamoDB item)</strong>
          <pre className="audit">{JSON.stringify(job, null, 2)}</pre>
        </div>
      ) : null}

      {log.length ? (
        <div className="card">
          <strong>Activity</strong>
          <pre className="audit">{log.join("\n")}</pre>
        </div>
      ) : null}
    </div>
  );
}
