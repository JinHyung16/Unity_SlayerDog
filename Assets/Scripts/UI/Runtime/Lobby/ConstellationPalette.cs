using System.Collections.Generic;
using Jinhyeong_Constellation;
using Jinhyeong_SkillSystem;
using Jinhyeong_UI.Framework;
using UnityEngine;

namespace Jinhyeong_UI.Lobby
{

    public static class ConstellationPalette
    {
        public static readonly Color EdgeIdle = new Color(0.26f, 0.18f, 0.40f, 1f);
        public static readonly Color EdgeOwned = new Color(0.18f, 0.90f, 1f, 1f);
        public static readonly Color EdgePath = new Color(1f, 0.93f, 0.32f, 1f);

        // 레퍼런스(Path of Exile 등): 안 쓴 길은 가늘고 어둡게, 연 길만 굵고 밝게
        public const float EdgeWidthIdle = 2.5f;
        public const float EdgeWidthOwned = 5.5f;
        public const float EdgeWidthPath = 7f;

        public const float EdgeIdleTint = 0.22f;

        // 고리마다 깔리는 궤도 안내선
        public static readonly Color OrbitColor = new Color(0.40f, 0.34f, 0.62f, 0.30f);
        public const float OrbitWidth = 2f;

        public static readonly Color FrameOwned = new Color(1f, 0.82f, 0.34f, 1f);
        public static readonly Color FrameReachable = new Color(0.95f, 0.97f, 1f, 1f);
        public static readonly Color FrameLocked = new Color(0.54f, 0.52f, 0.70f, 1f);
        public static readonly Color FrameGateShut = new Color(1f, 0.32f, 0.22f, 0.95f);
        public static readonly Color FrameSelected = new Color(1f, 0.30f, 0.72f, 1f);

        public static readonly Color IconOwned = new Color(1f, 1f, 1f, 1f);
        public static readonly Color IconReachable = new Color(1f, 1f, 1f, 1f);
        public static readonly Color IconLocked = new Color(0.72f, 0.70f, 0.84f, 1f);

        // 노드 테두리 안에 아이콘이 들어갈 여백 (노드 지름 대비)
        public const float IconInsetRatio = 0.15f;

        public static readonly Color EdgeShadow = new Color(0.02f, 0.01f, 0.05f, 0.9f);
        public const float EdgeShadowExtra = 5f;
        public static readonly Color EdgeCore = new Color(1f, 1f, 1f, 0.75f);

        public static readonly Color NodeLocked = new Color(0.16f, 0.10f, 0.26f, 1f);

        public const float LockedTint = 0.30f;
        public const float ReachableTint = 0.62f;

        public static readonly Color NodeGateShut = new Color(0.38f, 0.10f, 0.14f, 1f);

        public static readonly Color CoreColor = new Color(1f, 0.30f, 0.72f, 1f);

        // 10-04 사용자: 노드 · 엣지가 다닥다닥 — 크기를 약 25% 줄이고 그래프를 넓혔다 (가장 가까운 두 노드 사이 18 이상, 노드를 지나는 엣지 0)
        public static float SizeOf(EConstellationNodeType type)
        {
            switch (type)
            {
                case EConstellationNodeType.Core: return 112f;
                case EConstellationNodeType.Keystone: return 80f;
                case EConstellationNodeType.Skill: return 66f;
                case EConstellationNodeType.Gate: return 54f;
                case EConstellationNodeType.Notable: return 52f;
                case EConstellationNodeType.Level: return 38f;
                default: return 30f;
            }
        }

        public static string ShapeOf(EConstellationNodeType type)
        {
            switch (type)
            {
                case EConstellationNodeType.Skill: return UISkin.NodeSquare;
                case EConstellationNodeType.Core:
                case EConstellationNodeType.Keystone:
                case EConstellationNodeType.Notable: return UISkin.NodeKeystone;
                default: return UISkin.NodeRound;
            }
        }

        public static bool HasLabel(EConstellationNodeType type)
        {
            return type == EConstellationNodeType.Skill
                   || type == EConstellationNodeType.Notable
                   || type == EConstellationNodeType.Keystone
                   || type == EConstellationNodeType.Gate;
        }

        public static Dictionary<int, Color> BuildFamilyColors()
        {
            Dictionary<int, Color> map = new Dictionary<int, Color>(8);
            IReadOnlyList<ConstellationRegionData> regions = ConstellationRegionRegistry.All;
            for (int i = 0; i < regions.Count; i++)
            {
                Color c;
                if (ColorUtility.TryParseHtmlString(regions[i].Color, out c) == false)
                {
                    c = EdgeOwned;
                }
                map[(int)regions[i].Family] = c;
            }
            return map;
        }
    }
}
