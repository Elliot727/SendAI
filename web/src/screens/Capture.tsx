import { useRef } from "react";
import { Button } from "../components/Shell";

type Props = {
  error: string | null;
  onFile: (file: File) => void;
};

export function Capture({ error, onFile }: Props) {
  const camera = useRef<HTMLInputElement>(null);
  const library = useRef<HTMLInputElement>(null);

  function take(fileList: FileList | null) {
    const file = fileList?.[0];
    if (file) onFile(file);
  }

  return (
    <main className="capture">
      <div className="capture__copy">
        <h1>Read the wall.</h1>
        <p>Photograph a gym boulder. Confirm the holds that are in. Get a numbered sequence sized to your reach.</p>
      </div>
      <div className="capture__actions">
        {error ? <p className="banner banner--error">{error}</p> : null}
        <Button onClick={() => camera.current?.click()}>Photograph the problem</Button>
        <Button variant="ghost" onClick={() => library.current?.click()}>
          Upload a photo
        </Button>
        <p className="fine">
          Indoor commercial boulders. Holds are read with classical computer vision — no model, no cloud vision API.
          You confirm every hold before beta is built.
        </p>
      </div>
      <input
        ref={camera}
        className="sr"
        type="file"
        accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
        capture="environment"
        onChange={(event) => {
          take(event.target.files);
          event.target.value = "";
        }}
      />
      <input
        ref={library}
        className="sr"
        type="file"
        accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
        onChange={(event) => {
          take(event.target.files);
          event.target.value = "";
        }}
      />
    </main>
  );
}
