import React from "react";
export default function Landscape() {
  return (
    <svg
      aria-hidden="true"
      className="land"
      viewBox="0 0 920 240"
      preserveAspectRatio={
        window.innerWidth < 1000 ? "xMaxYMid slice" : "xMaxYMid meet"
      }
    >
      <defs>
        <linearGradient id="sky" x2=".7" y2="1">
          <stop stopColor="#c5ede6" />
          <stop offset="1" stopColor="#fff3cb" />
        </linearGradient>
        <linearGradient id="mist">
          <stop stopColor="#e4f5ee" />
          <stop offset=".23" stopColor="#e4f5ee" stopOpacity=".95" />
          <stop offset=".57" stopColor="#e4f5ee" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="hill" x2=".6" y2="1">
          <stop stopColor="#82cbb0" />
          <stop offset="1" stopColor="#26887b" />
        </linearGradient>
        <linearGradient id="deep" x2=".8" y2="1">
          <stop stopColor="#368d78" />
          <stop offset="1" stopColor="#075652" />
        </linearGradient>
        <filter id="grain">
          <feTurbulence
            type="fractalNoise"
            baseFrequency=".62"
            numOctaves="3"
            stitchTiles="stitch"
          />
        </filter>
        <g id="pine">
          <path d="M0 0 -6 18 -3 17 -9 29 -5 28 -12 40 -1 39 -1 45 1 45 1 39 12 40 5 28 9 29 3 17 6 18Z" />
        </g>
      </defs>
      <path fill="url(#sky)" d="M0 0h920v240H0z" />
      <circle cx="615" cy="77" r="49" fill="#fff4c6" />
      <circle cx="615" cy="77" r="39" fill="#ffda8d" />
      <g fill="#fff" opacity=".73">
        <path d="M418 57q34-3 45-12t29 0q18-4 30 7l36 5Z" />
        <path d="M806 47q29-3 37-10t29 1q11-4 28 5l18 4Z" />
        <path d="M536 90q15-5 37-7t45 7Z" />
      </g>
      <path
        fill="#b2ded0"
        d="M0 160 307 92 345 109 405 77 488 126 536 94 557 103 636 64 729 118 788 94 829 102 920 50V240H0Z"
      />
      <path
        fill="#95d1c0"
        d="M250 170 360 128 390 130 465 92 563 151 665 105 739 145 853 87 920 104V240H0Z"
      />
      <path
        fill="#70bcaa"
        d="M292 169 412 146 457 154 523 120 591 158 634 130 684 138 774 66 812 88 838 119 920 90V240H0Z"
      />
      <path
        fill="#51a493"
        d="m774 66 38 22 26 31 82-29v150H644l89-105 44-34-13-5Z"
      />
      <path
        fill="url(#hill)"
        d="M265 222Q397 111 530 159T781 144Q857 116 920 131V240H265Z"
      />
      <path
        fill="#98cfa2"
        d="M310 231Q443 202 562 173T721 113Q749 76 774 66 753 99 731 128 700 159 658 175L587 240H310Z"
      />
      <path
        fill="url(#deep)"
        d="M170 240Q338 143 461 179T677 211Q790 189 920 126V240Z"
      />
      <path
        fill="#ffebaf"
        d="M425 240C506 188 652 217 617 177S746 148 729 118Q721 98 774 66Q727 106 734 119C753 153 599 146 630 175S590 214 483 240Z"
      />
      <g fill="#f7b343" stroke="white" strokeWidth="3">
        {[
          [558, 205],
          [619, 161],
          [718, 135],
        ].map(([x, y]) => (
          <circle key={x} cx={x} cy={y} r="6" />
        ))}
      </g>
      <path stroke="#175b52" strokeWidth="3" d="M774 68V22" />
      <path
        fill="#f18e49"
        d="M775 23q13-6 24 1t21 0l-7 11 7 7q-12 6-22 0t-23 0Z"
      />
      <g stroke="#407e70" fill="none" strokeWidth="2.2" strokeLinecap="round">
        {[
          [536, 44],
          [563, 30],
          [578, 53],
        ].map(([x, y]) => (
          <path key={x} d={"M" + x + " " + y + "q7 0 10 6 3-6 11-6"} />
        ))}
      </g>
      {[
        [394, 190, 1.2],
        [425, 194, 1.7],
        [467, 201, 0.8],
        [523, 173, 0.52],
        [536, 174, 0.74],
        [678, 182, 0.86],
        [698, 182, 0.55],
        [841, 165, 0.9],
        [862, 163, 1.36],
        [902, 152, 1.7],
        [812, 215, 1.35],
        [854, 231, 2],
        [891, 228, 2.4],
        [917, 227, 1.74],
        [751, 226, 0.75],
        [773, 224, 1.15],
      ].map(([x, y, s]) => (
        <use
          key={x}
          href="#pine"
          fill={y > 190 ? "#10534c" : "#277c68"}
          transform={
            "translate(" + x + "," + y + ") scale(" + s + ") translate(0,-44)"
          }
        />
      ))}
      <path fill="#104f49" d="M633 240Q783 223 920 186V240Z" />
      <path filter="url(#grain)" opacity=".095" d="M0 0h920v240H0Z" />
      <path fill="url(#mist)" d="M0 0h920v240H0Z" />
    </svg>
  );
}
