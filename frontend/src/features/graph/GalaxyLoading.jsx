import { useEffect, useState } from 'react';

export const GALAXY_LOADING_MESSAGES = [
  'Retrieving service records across the fleet…',
  'There are a lot of them — hang on…',
  'Pulling aircraft hubs and correction links…',
  'Almost there — stitching the constellation…',
  'You are about to see the whole galaxy…',
  'Warming up the 3D layout engines…',
];

const ROTATE_MS = 3500;

/** Rotating copy + retrieval animation while the full-fleet graph loads. */
export default function GalaxyLoading({ messages = GALAXY_LOADING_MESSAGES }) {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const id = setInterval(() => {
      setIndex((i) => (i + 1) % messages.length);
    }, ROTATE_MS);
    return () => clearInterval(id);
  }, [messages]);

  const message = messages[index] || messages[0];

  return (
    <div
      className="graph-galaxy-loading flex h-full min-h-[320px] flex-col items-center justify-center gap-8 p-8 md:min-h-[520px]"
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <div className="graph-galaxy-orbit" aria-hidden="true">
        <span className="graph-galaxy-core" />
        <span className="graph-galaxy-ring graph-galaxy-ring--a" />
        <span className="graph-galaxy-ring graph-galaxy-ring--b" />
        <span className="graph-galaxy-ring graph-galaxy-ring--c" />
        <span className="graph-galaxy-dot graph-galaxy-dot--1" />
        <span className="graph-galaxy-dot graph-galaxy-dot--2" />
        <span className="graph-galaxy-dot graph-galaxy-dot--3" />
        <span className="graph-galaxy-dot graph-galaxy-dot--4" />
        <span className="graph-galaxy-beam" />
      </div>

      <div className="max-w-md text-center">
        <p
          key={index}
          className="graph-galaxy-message font-brand text-lg text-primary md:text-xl"
        >
          {message}
        </p>
        <p className="mt-3 font-sans text-sm text-secondary">
          Full-fleet load is heavier than a single aircraft — this can take a moment.
        </p>
        <div className="graph-galaxy-progress mt-5" aria-hidden="true">
          <span />
        </div>
      </div>
    </div>
  );
}
