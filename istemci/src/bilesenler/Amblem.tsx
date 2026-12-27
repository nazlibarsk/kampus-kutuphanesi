interface AmblemProps {
  boyut: number; // piksel (kare)
}

// KiTapÜs amblemi: "ü" harfi gibi duran açık bir kitap (iki nokta + kitap).
// public/amblem.svg (sekme simgesi) ile aynı çizim. aria-hidden: yanında site adı
// yazılı olduğu için ekran okuyucu amblemi ayrıca okumaz.
export function Amblem({ boyut }: AmblemProps) {
  return (
    <svg
      className="amblem"
      width={boyut}
      height={boyut}
      viewBox="0 0 120 120"
      aria-hidden="true"
      focusable="false"
    >
      <rect width="120" height="120" rx="28" fill="#1F4E79" />
      <circle cx="42" cy="32" r="8" fill="#F2B84B" />
      <circle cx="78" cy="32" r="8" fill="#F2B84B" />
      <path d="M24 50Q46 47 60 60Q74 47 96 50V70Q96 98 60 98Q24 98 24 70Z" fill="#FFFFFF" />
      <path d="M60 60V98" stroke="#1F4E79" strokeWidth="5" />
    </svg>
  );
}
