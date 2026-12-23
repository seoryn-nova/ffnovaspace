Shader "BRMobile/SplattedTerrainLightmapTopViewBlend" {
	Properties {
		[Header(AllLayerControl)] _Tilling ("Tile(RGBA)", Vector) = (1,1,1,1)
		_HeightLow ("Height Map LowFactor", Vector) = (0.2,0,0.5,0.2)
		_HeightHigh ("Height Map HighFactor", Vector) = (0.3,0.4,0.7,0.45)
		_Gloss ("Gloss", Vector) = (1,1,1,1)
		_SpecPower ("Spec Power", Vector) = (1,1,1,1)
		_SpecLow ("Spec Map LowFactor", Vector) = (0.2,0,0.5,0.2)
		_SpecHigh ("Spec Map HighFactor", Vector) = (0.3,0.4,0.7,0.45)
		_RimWeightPower ("Rim Weight Power", Vector) = (7.1,5,5,7)
		_RimWeightStrength ("Rim Weight Strength", Vector) = (0,0,2.4,0)
		_WorldSpaceLightDir ("Obj Space Light Dir", Vector) = (0.816,0.353,0.459,0)
		[Header(FirstMapInfo)] [NoScaleOffset] _Splat0 ("Layer 0(R)", 2D) = "white" {}
		[NoScaleOffset] _Normal0 ("Layer 0 Normal", 2D) = "bump" {}
		_SpecColor1 ("Spec Color 0", Vector) = (1,1,1,1)
		_AmbientColor1 ("Layer 0 2 3 Ambient Color", Vector) = (0.5,0.5,0.6,1)
		[Header(SecondMapInfo)] [NoScaleOffset] _Splat1 ("Layer 1(G)", 2D) = "white" {}
		_AmbientColor2 ("Layer 1 Ambient Color", Vector) = (0.5,0.5,0.6,1)
		[Header(ThirdMapInfo)] [NoScaleOffset] _Splat2 ("Layer 2(B)", 2D) = "white" {}
		[NoScaleOffset] _SandRimTex ("Sand Rim Tex", 2D) = "" {}
		_RimColor3 ("Sand Rim Color", Vector) = (1,1,1,1)
		[Header(ForthMapInfo)] [NoScaleOffset] _Splat3 ("Layer 3(Invert)", 2D) = "white" {}
		[Header(OtherInfo)] _Control ("Mask(RGB)", 2D) = "red" {}
		_LightMap ("LightMap", 2D) = "white" {}
		_BlendWeight ("Blend Weight", Range(0, 1)) = 0.8
		[Space(20)] [Header(TopView)] [Toggle] _TOP_VIEW_BLEND ("TopViewBlend", Float) = 0
		_WholeAmbientColor ("Whole Ambient Color", Vector) = (1,1,1,1)
		[NoScaleOffset] _WholeDiffuse ("Whole Diffuse", 2D) = "" {}
		[NoScaleOffset] _WholeNormal ("Whole Normal", 2D) = "bump" {}
		[Header(Fade)] _FadeNearFar ("Near(X) Far(Y)", Vector) = (210,420,0,0)
		[Header(ShadowBlob)] _ShadowBlob ("ShadowBlob", 2D) = "white" {}
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType" = "Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
			};

			struct Vertex_Stage_Output
			{
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			float4 frag(Vertex_Stage_Output input) : SV_TARGET
			{
				return float4(1.0, 1.0, 1.0, 1.0); // RGBA
			}

			ENDHLSL
		}
	}
	//CustomEditor "TACommonShaderEditor"
}