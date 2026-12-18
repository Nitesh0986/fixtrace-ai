import React, { useState } from "react";
import { Box, MoveHorizontal, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";
import type { DetectedObject } from "../types";

interface BeforeAfterSliderProps {
  beforeUrl: string | null;
  afterUrl: string | null;
  beforeLabel?: string;
  afterLabel?: string;
  detectedBoxes?: DetectedObject[];
}

export const BeforeAfterSlider: React.FC<BeforeAfterSliderProps> = ({
  beforeUrl,
  afterUrl,
  beforeLabel = "BEFORE INTERVENTION",
  afterLabel = "AFTER INTERVENTION",
  detectedBoxes = [],
}) => {
  const [sliderPos, setSliderPos] = useState(50);
  const [zoom, setZoom] = useState(1);
  const [showBoxes, setShowBoxes] = useState(true);

  if (!beforeUrl && !afterUrl) {
    return (
      <div className="h-80 rounded-xl border border-dashed border-slate-700 bg-[#080D18] flex items-center justify-center text-sm text-[#94A3B8]">
        Upload Before & After photographs to launch interactive visual comparison.
      </div>
    );
  }

  const boxesWithCoords = detectedBoxes.filter((b) => Array.isArray(b.bbox) && b.bbox.length === 4);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#94A3B8]">
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 rounded bg-[#151F30] border border-slate-700 text-[#F4F7FC]">
            Slider: {sliderPos}%
          </span>
          {boxesWithCoords.length > 0 && (
            <button
              type="button"
              onClick={() => setShowBoxes(!showBoxes)}
              aria-pressed={showBoxes}
              className={`px-2 py-0.5 rounded border inline-flex items-center gap-1 transition-colors ${
                showBoxes
                  ? "bg-[#35D6C5]/15 border-[#35D6C5]/40 text-[#35D6C5]"
                  : "bg-[#151F30] border-slate-700 text-slate-300"
              }`}
            >
              <Box className="w-3 h-3" />
              {showBoxes ? `Boxes (${boxesWithCoords.length})` : "Show Boxes"}
            </button>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(1, +(z - 0.25).toFixed(2)))}
            className="p-1.5 rounded bg-[#151F30] border border-slate-700 hover:border-[#35D6C5] text-slate-200 focus-visible:ring-2 focus-visible:ring-[#35D6C5]"
            aria-label="Zoom out"
            title="Zoom out"
          >
            <ZoomOut className="w-3.5 h-3.5" />
          </button>
          <span className="px-2 py-0.5 bg-[#151F30] border border-slate-700 rounded text-slate-200">
            {Math.round(zoom * 100)}%
          </span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(2.5, +(z + 0.25).toFixed(2)))}
            className="p-1.5 rounded bg-[#151F30] border border-slate-700 hover:border-[#35D6C5] text-slate-200 focus-visible:ring-2 focus-visible:ring-[#35D6C5]"
            aria-label="Zoom in"
            title="Zoom in"
          >
            <ZoomIn className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={() => {
              setZoom(1);
              setSliderPos(50);
            }}
            className="p-1.5 rounded bg-[#151F30] border border-slate-700 hover:border-[#35D6C5] text-slate-200 focus-visible:ring-2 focus-visible:ring-[#35D6C5]"
            aria-label="Reset comparison view"
            title="Reset view"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="relative h-80 md:h-96 w-full overflow-hidden rounded-xl border border-slate-700/80 bg-[#080D18] select-none">
        {/* After image (base layer) + optional detection bounding boxes */}
        {afterUrl ? (
          <div
            style={{ transform: `scale(${zoom})` }}
            className="absolute inset-0 w-full h-full transition-transform duration-150"
          >
            <img
              src={afterUrl}
              alt="Post-intervention road infrastructure evidence"
              className="w-full h-full object-contain"
            />
            {showBoxes && boxesWithCoords.length > 0 && (
              <svg
                viewBox="0 0 640 480"
                preserveAspectRatio="xMidYMid meet"
                className="absolute inset-0 w-full h-full pointer-events-none"
                aria-label="CV detected candidate regions"
              >
                {boxesWithCoords.map((det, idx) => {
                  const [x1, y1, x2, y2] = det.bbox as number[];
                  return (
                    <g key={idx}>
                      <rect
                        x={x1}
                        y={y1}
                        width={Math.max(8, x2 - x1)}
                        height={Math.max(8, y2 - y1)}
                        fill="rgba(53, 214, 197, 0.08)"
                        stroke="#35D6C5"
                        strokeWidth="2.5"
                        strokeDasharray="6 3"
                      />
                      <rect
                        x={x1}
                        y={Math.max(0, y1 - 18)}
                        width={170}
                        height={18}
                        fill="rgba(8, 13, 24, 0.88)"
                      />
                      <text
                        x={x1 + 4}
                        y={Math.max(12, y1 - 5)}
                        fill="#35D6C5"
                        fontSize="11"
                        fontWeight="600"
                        fontFamily="monospace"
                      >
                        {det.object} ({Math.round(det.confidence * 100)}%)
                      </text>
                    </g>
                  );
                })}
              </svg>
            )}
          </div>
        ) : (
          <div className="absolute inset-0 flex items-center justify-center text-sm text-[#94A3B8]">
            No post-intervention photograph uploaded yet.
          </div>
        )}

        {/* Before image (clipped left overlay) */}
        {beforeUrl && (
          <div
            className="absolute inset-0 overflow-hidden"
            style={{ clipPath: `inset(0 ${100 - sliderPos}% 0 0)` }}
          >
            <img
              src={beforeUrl}
              alt="Pre-intervention hazardous road condition"
              style={{ transform: `scale(${zoom})` }}
              className="w-full h-full object-contain transition-transform duration-150"
            />
          </div>
        )}

        {/* Divider Line */}
        {beforeUrl && afterUrl && (
          <div
            className="absolute top-0 bottom-0 w-0.5 bg-[#35D6C5] shadow-[0_0_8px_rgba(53,214,197,0.8)] pointer-events-none"
            style={{ left: `${sliderPos}%` }}
          >
            <div className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2 w-8 h-8 rounded-full bg-[#101827] border-2 border-[#35D6C5] flex items-center justify-center text-[#35D6C5]">
              <MoveHorizontal className="w-4 h-4" />
            </div>
          </div>
        )}

        {/* Corner Labels */}
        <span className="absolute top-3 left-3 px-2.5 py-1 rounded bg-[#080D18]/85 border border-slate-700 text-[10px] font-semibold tracking-wider text-slate-200">
          {beforeLabel}
        </span>
        <span className="absolute top-3 right-3 px-2.5 py-1 rounded bg-[#080D18]/85 border border-[#35D6C5]/40 text-[10px] font-semibold tracking-wider text-[#35D6C5]">
          {afterLabel}
        </span>
      </div>

      {beforeUrl && afterUrl && (
        <input
          type="range"
          min={0}
          max={100}
          value={sliderPos}
          onChange={(e) => setSliderPos(Number(e.target.value))}
          aria-label="Before and after comparison slider"
          className="w-full accent-[#35D6C5] cursor-ew-resize"
        />
      )}
    </div>
  );
};
