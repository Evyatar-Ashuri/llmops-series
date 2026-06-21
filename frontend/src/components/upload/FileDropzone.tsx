import { useCallback, useRef, useState } from "react";
import { SUPPORTED_EXTENSIONS } from "../../lib/constants";
import { validateFiles } from "../../lib/fileUtils";
import { ErrorMessage } from "../ui/ErrorMessage";

interface FileDropzoneProps {
  disabled?: boolean;
  onFilesSelected: (files: File[]) => void;
}

export function FileDropzone({ disabled = false, onFilesSelected }: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [validationErrors, setValidationErrors] = useState<string[]>([]);

  const handleFiles = useCallback(
    (fileList: FileList | null) => {
      if (!fileList?.length || disabled) {
        return;
      }

      const { valid, errors } = validateFiles(Array.from(fileList));
      setValidationErrors(errors);

      if (valid.length > 0) {
        onFilesSelected(valid);
      }
    },
    [disabled, onFilesSelected],
  );

  const accept = SUPPORTED_EXTENSIONS.join(",");

  return (
    <div className="space-y-2">
      <div
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-label="Upload documents"
        aria-disabled={disabled}
        onKeyDown={(event) => {
          if (disabled) {
            return;
          }
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            inputRef.current?.click();
          }
        }}
        onClick={() => {
          if (!disabled) {
            inputRef.current?.click();
          }
        }}
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) {
            setDragOver(true);
          }
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragOver(false);
          handleFiles(event.dataTransfer.files);
        }}
        className={[
          "flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-4 py-8 text-center transition",
          disabled
            ? "cursor-not-allowed border-slate-800 bg-slate-900/30 opacity-60"
            : dragOver
              ? "border-sky-400 bg-sky-500/10"
              : "border-slate-700 bg-slate-900/50 hover:border-slate-600",
        ].join(" ")}
      >
        <p className="text-sm font-medium text-slate-300">
          Drop files here or click to browse
        </p>
        <p className="mt-1 text-xs text-slate-500">
          PDF, DOCX, TXT, and more — max 25 MB each
        </p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept={accept}
          disabled={disabled}
          className="hidden"
          onChange={(event) => {
            handleFiles(event.target.files);
            event.target.value = "";
          }}
        />
      </div>

      {validationErrors.length > 0 ? (
        <div className="space-y-1">
          {validationErrors.map((error) => (
            <ErrorMessage key={error} message={error} />
          ))}
        </div>
      ) : null}
    </div>
  );
}
