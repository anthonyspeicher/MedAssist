import { useState } from "react";
import "./App.css";

export default function App() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const selectFile = (e) => {
    const image = e.target.files[0];
    if (!image) return;

    setFile(image);
    setPreview(URL.createObjectURL(image));
    setResult(null);
  };

  const handleUpload = async () => {
    if (!file) return;

    setLoading(true);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("http://localhost:8000/analyze/", {
        method: "POST",
        body: formData,
      });

      const data = await res.json();
      if (res.ok) setResult(data);
      else alert(data.detail);
    } catch (err) {
      alert("Unable to connect to backend.");
      console.error(err);
    }

    setLoading(false);
  };

  return (
    <div className="app">

      <div className="card">

        <h1>MedAssist AI</h1>
        <p className="subtitle">
          AI-powered Chest X-Ray Analysis
        </p>

        <label className="uploadBox">

          {preview ? (
            <img
              src={preview}
              alt="preview"
              className="preview"
            />
          ) : (
            <>
              <h2>Upload X-Ray</h2>
              <p>Click to choose an image</p>
            </>
          )}

          <input
            type="file"
            accept="image/*"
            onChange={selectFile}
            hidden
          />

        </label>

        <button
          onClick={handleUpload}
          disabled={!file || loading}
          className="uploadButton"
        >
          {loading ? "Analyzing..." : "Analyze Image"}
        </button>

        {loading && (
          <div className="loader"></div>
        )}

        {result && (
          <div className="results">

            <h2>Analysis</h2>

            <pre>
              {JSON.stringify(result, null, 2)}
            </pre>

          </div>
        )}

      </div>

    </div>
  );
}
