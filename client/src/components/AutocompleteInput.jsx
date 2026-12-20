import React, { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { fetchSuggest } from "../api.js";

export default function AutocompleteInput({
  label,
  icon: Icon,
  placeholder,
  value,
  onChange,
  field = "place",
}) {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const wrapRef = useRef(null);
  const timerRef = useRef(null);

  useEffect(() => {
    const onDocClick = (e) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const fetchSuggestions = (query) => {
    clearTimeout(timerRef.current);
    timerRef.current = setTimeout(async () => {
      try {
        const data = await fetchSuggest(field, query, 10);
        setItems(data.suggestions || []);
      } catch {
        setItems([]);
      }
    }, 140);
  };

  return (
    <div className="field-group" ref={wrapRef}>
      <label className="field-label">
        {Icon && <Icon size={13} />}
        {label}
      </label>
      <div className="input-wrap">
        <input
          type="text"
          className="text-input"
          placeholder={placeholder}
          value={value}
          onFocus={() => {
            setOpen(true);
            fetchSuggestions(value);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === "Escape") {
              setOpen(false);
            }
          }}
          onChange={(e) => {
            const v = e.target.value;
            onChange(v);
            setOpen(true);
            fetchSuggestions(v);
          }}
        />
        {value && (
          <button
            type="button"
            className="clear-input-btn"
            aria-label={`Clear ${label}`}
            onClick={() => {
              onChange("");
              setItems([]);
            }}
          >
            <X size={15} />
          </button>
        )}
      </div>

      {open && items.length > 0 && (
        <ul className="ac-menu">
          {items.map((it) => (
            <li
              key={`${it.value}-${it.label}`}
              className="ac-item"
              onMouseDown={(e) => {
                e.preventDefault();
                onChange(it.label);
                setOpen(false);
              }}
            >
              <span>{it.label}</span>
              <span className="ac-count">{it.count.toLocaleString()} trips</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
