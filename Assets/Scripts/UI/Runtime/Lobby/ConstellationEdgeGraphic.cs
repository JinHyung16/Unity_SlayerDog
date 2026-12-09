using System.Collections.Generic;
using Jinhyeong_Constellation;
using UnityEngine;
using UnityEngine.UI;

namespace Jinhyeong_UI.Lobby
{

    public class ConstellationEdgeGraphic : MaskableGraphic
    {
        private ConstellationGraph _graph;
        private readonly HashSet<int> _pathPreview = new HashSet<int>();

        private Dictionary<int, Color> _familyColor;

        public void Setup(ConstellationGraph graph, Dictionary<int, Color> familyColor)
        {
            _graph = graph;
            _familyColor = familyColor;
            SetVerticesDirty();
        }

        public void SetPathPreview(List<int> path)
        {
            _pathPreview.Clear();
            if (path != null)
            {
                for (int i = 0; i < path.Count; i++)
                {
                    _pathPreview.Add(path[i]);
                }
            }
            SetVerticesDirty();
        }

        public void Refresh()
        {
            SetVerticesDirty();
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (_graph == null)
            {
                return;
            }

            AddOrbits(vh);

            // 그림자를 전부 깐 뒤 선을 올린다 — 겹치는 자리에서 그림자가 남의 선을 덮지 않게
            for (int pass = 0; pass < 2; pass++)
            {
                for (int i = 0; i < _graph.EdgeCount; i++)
                {
                    ConstellationNode a = _graph.Get(_graph.EdgeA[i]);
                    ConstellationNode b = _graph.Get(_graph.EdgeB[i]);
                    if (a == null || b == null)
                    {
                        continue;
                    }
                    Resolve(a, b, out Color color, out float width);
                    if (pass == 0)
                    {
                        if (width > ConstellationPalette.EdgeWidthIdle)
                        {
                            AddLine(vh, a.X, a.Y, b.X, b.Y, ConstellationPalette.EdgeShadow, width + ConstellationPalette.EdgeShadowExtra);
                        }
                        continue;
                    }
                    AddLine(vh, a.X, a.Y, b.X, b.Y, color, width);
                    if (width > ConstellationPalette.EdgeWidthIdle)
                    {
                        // 열린 길과 미리보기는 가운데 흰 심지로 빛나게
                        AddLine(vh, a.X, a.Y, b.X, b.Y, ConstellationPalette.EdgeCore, width * 0.3f);
                    }
                }
            }
        }

        // 고리 반경마다 타원(세로를 AspectY 로 눌렀다) 안내선
        private static void AddOrbits(VertexHelper vh)
        {
            const int Steps = 96;
            float[] ring = Jinhyeong_Common.CommonConfig.Constellation.RingRadius;
            float k = Jinhyeong_Common.CommonConfig.Constellation.AspectY;
            for (int r = 0; r < ring.Length; r++)
            {
                float px = ring[r];
                float py = 0f;
                for (int i = 1; i <= Steps; i++)
                {
                    float t = Mathf.PI * 2f * i / Steps;
                    float x = Mathf.Cos(t) * ring[r];
                    float y = Mathf.Sin(t) * ring[r] * k;
                    AddLine(vh, px, py, x, y, ConstellationPalette.OrbitColor, ConstellationPalette.OrbitWidth);
                    px = x;
                    py = y;
                }
            }
        }

        private static void AddLine(VertexHelper vh, float ax, float ay, float bx, float by, Color color, float width)
        {
            float dx = bx - ax;
            float dy = by - ay;
            float len = Mathf.Sqrt(dx * dx + dy * dy);
            if (len < 0.001f)
            {
                return;
            }

            float nx = -dy / len * width * 0.5f;
            float ny = dx / len * width * 0.5f;

            UIVertex v = UIVertex.simpleVert;
            v.color = color;

            int start = vh.currentVertCount;

            v.position = new Vector3(ax + nx, ay + ny, 0f);
            vh.AddVert(v);
            v.position = new Vector3(bx + nx, by + ny, 0f);
            vh.AddVert(v);
            v.position = new Vector3(bx - nx, by - ny, 0f);
            vh.AddVert(v);
            v.position = new Vector3(ax - nx, ay - ny, 0f);
            vh.AddVert(v);

            vh.AddTriangle(start, start + 1, start + 2);
            vh.AddTriangle(start + 2, start + 3, start);
        }

        private void Resolve(ConstellationNode a, ConstellationNode b, out Color color, out float width)
        {
            bool previewA = _pathPreview.Contains(a.Id);
            bool previewB = _pathPreview.Contains(b.Id);
            bool ownedA = ConstellationManager.IsOwned(a.Id);
            bool ownedB = ConstellationManager.IsOwned(b.Id);

            if ((previewA && (previewB || ownedB)) || (previewB && ownedA))
            {
                color = ConstellationPalette.EdgePath;
                width = ConstellationPalette.EdgeWidthPath;
                return;
            }
            if (ownedA && ownedB)
            {
                color = FamilyColor(a, b);
                width = ConstellationPalette.EdgeWidthOwned;
                return;
            }

            color = Color.Lerp(ConstellationPalette.EdgeIdle, FamilyColor(a, b), ConstellationPalette.EdgeIdleTint);
            width = ConstellationPalette.EdgeWidthIdle;
        }

        private Color FamilyColor(ConstellationNode a, ConstellationNode b)
        {
            if (_familyColor == null)
            {
                return ConstellationPalette.EdgeOwned;
            }
            if (_familyColor.TryGetValue((int)a.Family, out Color ca))
            {
                return ca;
            }
            if (_familyColor.TryGetValue((int)b.Family, out Color cb))
            {
                return cb;
            }
            return ConstellationPalette.EdgeOwned;
        }
    }
}
