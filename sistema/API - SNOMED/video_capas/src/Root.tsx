import React from "react";
import { Composition } from "remotion";
import { VideoCapas } from "./Video";
import T from "./tiempos.json";

export const Raiz: React.FC = () => (
  <Composition
    id="VideoCapas"
    component={VideoCapas}
    durationInFrames={T.total}
    fps={T.fps}
    width={1920}
    height={1080}
  />
);
