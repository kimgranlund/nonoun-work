/** Serialize as plain JSON. The generator checks IDs, type membership, paths and links. */
export interface Inventory {
  schemaVersion: 1;
  project: string;
  revision: string;
  components: Component[];
  /** Omit if discovery was not performed. Empty means discovery found zero.
   * Write each name as found: one in another case or with spaces is reported as a difference. */
  discovered?: string[];
}

export type Detail = string | string[];
export interface Component {
  id: string;
  name: string;
  /** A type key from taxonomy.json. */
  type: string;
  purpose: string;
  owner: string;
  status: 'proposed' | 'documented' | 'implemented' | 'deprecated';
  sources: string[];
  example?: string;
  surface?: string;
  design?: string;
  delivery?: string;
  template?: 'control' | 'reference' | 'composite' | 'workflow';
  /** Other names for this component. Each resolves to one ID, so no two components may share one. */
  aliases?: string[];
  /** Text the product shows on it, as written there. Components may share a label. Search only, never lookup. */
  labels?: string[];
  children?: string[];
  anatomy?: Detail;
  geometry?: Detail;
  tokens?: Detail;
  variants?: Detail;
  states?: Detail;
  accessibility?: Detail;
  content?: Detail;
  responsive?: Detail;
  motion?: Detail;
  alternatives?: Detail;
  verification?: Detail;
  interaction?: Detail;
  keyboard?: Detail;
  api?: Detail;
  recovery?: Detail;
  meaning?: Detail;
  format?: Detail;
  updates?: Detail;
  composition?: Detail;
  preconditions?: Detail;
}
