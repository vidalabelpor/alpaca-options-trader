"use client";

import { useState } from "react";
import { motion, useMotionValue, useTransform, type PanInfo } from "framer-motion";
import { Heart, X, Star, MapPin, AtSign } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Vendor } from "@/lib/data/types";
import { VENDOR_CATEGORY_LABELS } from "@/lib/data/types";

export type Decision = "like" | "pass" | "super_like";

export function VendorCard({
  vendor,
  score,
  reason,
  onDecision,
  isTop,
}: {
  vendor: Vendor;
  score: number;
  reason: string;
  onDecision: (d: Decision) => void;
  isTop: boolean;
}) {
  const x = useMotionValue(0);
  const y = useMotionValue(0);
  const rotate = useTransform(x, [-300, 300], [-18, 18]);
  const likeOpacity = useTransform(x, [40, 160], [0, 1]);
  const passOpacity = useTransform(x, [-160, -40], [1, 0]);
  const superOpacity = useTransform(y, [-160, -40], [1, 0]);

  const [photoIdx, setPhotoIdx] = useState(0);

  const handleDragEnd = (_: unknown, info: PanInfo) => {
    if (info.offset.x > 140) onDecision("like");
    else if (info.offset.x < -140) onDecision("pass");
    else if (info.offset.y < -140) onDecision("super_like");
  };

  return (
    <motion.div
      className={cn(
        "absolute inset-0 rounded-3xl overflow-hidden border border-[var(--border)] bg-[var(--card)] shadow-xl",
        !isTop && "pointer-events-none",
      )}
      style={{ x, y, rotate }}
      drag={isTop}
      dragConstraints={{ left: 0, right: 0, top: 0, bottom: 0 }}
      dragElastic={0.6}
      onDragEnd={handleDragEnd}
      animate={isTop ? { scale: 1 } : { scale: 0.95 }}
      whileTap={{ cursor: "grabbing" }}
    >
      <div className="relative h-3/5 bg-[var(--muted)]">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={vendor.portfolioImageUrls[photoIdx % vendor.portfolioImageUrls.length]}
          alt={vendor.name}
          className="w-full h-full object-cover"
          draggable={false}
        />
        {vendor.portfolioImageUrls.length > 1 && (
          <div className="absolute top-3 left-3 right-3 flex gap-1">
            {vendor.portfolioImageUrls.slice(0, 6).map((_, i) => (
              <button
                key={i}
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setPhotoIdx(i);
                }}
                className={cn(
                  "h-1 rounded-full flex-1 transition",
                  i === photoIdx % vendor.portfolioImageUrls.length
                    ? "bg-white"
                    : "bg-white/40",
                )}
              />
            ))}
          </div>
        )}
        <motion.div
          className="absolute top-6 left-6 border-4 border-[var(--success)] text-[var(--success)] font-serif text-3xl px-3 py-1 rounded-xl rotate-[-12deg]"
          style={{ opacity: likeOpacity }}
        >
          LOVE
        </motion.div>
        <motion.div
          className="absolute top-6 right-6 border-4 border-[var(--destructive)] text-[var(--destructive)] font-serif text-3xl px-3 py-1 rounded-xl rotate-[12deg]"
          style={{ opacity: passOpacity }}
        >
          PASS
        </motion.div>
        <motion.div
          className="absolute top-6 left-1/2 -translate-x-1/2 border-4 border-[var(--primary)] text-[var(--primary)] font-serif text-2xl px-3 py-1 rounded-xl"
          style={{ opacity: superOpacity }}
        >
          ★ MUST
        </motion.div>
      </div>
      <div className="h-2/5 p-5 flex flex-col">
        <div className="flex items-start justify-between gap-3 mb-2">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-[10px] uppercase tracking-wider text-[var(--muted-foreground)]">
                {VENDOR_CATEGORY_LABELS[vendor.category]}
              </span>
              {vendor.priceTier && (
                <span className="text-xs text-[var(--muted-foreground)]">
                  {"$".repeat(vendor.priceTier)}
                </span>
              )}
            </div>
            <h2 className="font-serif text-2xl leading-tight">{vendor.name}</h2>
            <div className="flex items-center gap-3 text-xs text-[var(--muted-foreground)] mt-1">
              {vendor.city && (
                <span className="flex items-center gap-1">
                  <MapPin className="h-3 w-3" />
                  {vendor.city}
                </span>
              )}
              {vendor.instagramHandle && (
                <span className="flex items-center gap-1">
                  <AtSign className="h-3 w-3" />{vendor.instagramHandle}
                </span>
              )}
            </div>
          </div>
          <div className="text-right shrink-0">
            <div className="font-serif text-2xl text-[var(--primary)]">{score}</div>
            <div className="text-[10px] uppercase tracking-wider text-[var(--muted-foreground)]">
              vibe match
            </div>
          </div>
        </div>
        <p className="text-sm text-[var(--muted-foreground)] flex-1 leading-relaxed">
          {reason}
        </p>
        <div className="flex flex-wrap gap-1 mt-3">
          {vendor.styleTags.slice(0, 6).map((t) => (
            <span
              key={t}
              className="text-[10px] uppercase tracking-wider bg-[var(--muted)] text-[var(--muted-foreground)] px-2 py-0.5 rounded-full"
            >
              {t}
            </span>
          ))}
        </div>
      </div>
    </motion.div>
  );
}

export function DeckActionButtons({
  onDecision,
  disabled,
}: {
  onDecision: (d: Decision) => void;
  disabled?: boolean;
}) {
  return (
    <div className="flex items-center justify-center gap-6 mt-6">
      <button
        type="button"
        onClick={() => onDecision("pass")}
        disabled={disabled}
        className="h-14 w-14 rounded-full bg-[var(--card)] border border-[var(--border)] shadow-md flex items-center justify-center text-[var(--destructive)] hover:scale-105 active:scale-95 transition disabled:opacity-50"
        aria-label="Pass"
      >
        <X className="h-6 w-6" />
      </button>
      <button
        type="button"
        onClick={() => onDecision("super_like")}
        disabled={disabled}
        className="h-12 w-12 rounded-full bg-[var(--card)] border border-[var(--border)] shadow-md flex items-center justify-center text-[var(--primary)] hover:scale-105 active:scale-95 transition disabled:opacity-50"
        aria-label="Super like"
      >
        <Star className="h-5 w-5" />
      </button>
      <button
        type="button"
        onClick={() => onDecision("like")}
        disabled={disabled}
        className="h-14 w-14 rounded-full bg-[var(--primary)] text-[var(--primary-foreground)] shadow-md flex items-center justify-center hover:scale-105 active:scale-95 transition disabled:opacity-50"
        aria-label="Like"
      >
        <Heart className="h-6 w-6" />
      </button>
    </div>
  );
}
