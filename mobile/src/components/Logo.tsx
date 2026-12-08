import Svg, { Circle, G, Path, Rect } from 'react-native-svg';
import { brand } from '@texeye/shared';

/** TexEye AI mark: woven warp and weft with the inspection "eye". */
export function LogoMark({ size = 40 }: { size?: number }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 32 32" accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      <Rect width={32} height={32} rx={8} fill={brand.graphite} />
      <G strokeWidth={2} fill="none" strokeLinecap="round">
        <Path d="M8 11h16M8 16h16M8 21h16" stroke={brand.mutedGrey} opacity={0.45} />
        <Path d="M11 8v16M16 8v16M21 8v16" stroke={brand.copper} />
      </G>
      <Circle cx={16} cy={16} r={3.2} fill={brand.copper} />
    </Svg>
  );
}
