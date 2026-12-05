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
        <p className="kicker">Indoor boulders</p>
        <h1>Read the wall.</h1>
        <p>
          Photograph or upload a gym problem. Confirm the holds that are in. Get a numbered sequence
          sized to your reach.
        </p>
      </div>
      <div className="capture__actions">
        {error ? (
          <p className="banner banner--error" role="alert">
            {error}
          </p>
        ) : null}
        <Button onClick={() => camera.current?.click()}>Photograph the problem</Button>
        <Button variant="ghost" onClick={() => library.current?.click()}>
          Upload a photo
        </Button>
        <p className="fine">JPEG or PNG. You confirm every hold — nothing is marked used until you tap it.</p>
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
