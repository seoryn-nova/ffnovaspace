Shader "BRMobile/ArtVFX/Avatar/Skin_Dissolve" {
	Properties {
		_MainTex ("Diffuse map", 2D) = "white" {}
		_Ambientlight ("Ambient light", Range(0, 8)) = 0
		_SpecularColor ("Specular Color", Vector) = (1,1,1,1)
		_SpecularmapGlossA ("Specular map(Gloss A)", 2D) = "white" {}
		_SpecularIntensity ("Specular Intensity", Range(0, 8)) = 0.9
		_Gloss ("Gloss", Range(0, 128)) = 64
		_Normalmap ("Normal map", 2D) = "bump" {}
		_NormalIntensity ("Normal Intensity", Range(0, 2)) = 0.79
		_BaldnessMask ("Baldness Texture Mask", 2D) = "black" {}
		_SkinTexture ("Skin Texture", 2D) = "white" {}
		_SkinNormal ("Skin Normal", 2D) = "white" {}
		_Contrast ("Contrast", Range(-1, 1)) = 1
		_RimColor ("Rim Color", Vector) = (1,1,1,1)
		_RimPower ("Rim Power", Range(-20, 20)) = 4
		[HideInInspector] _AlphaMask ("Alpha Mask", Float) = 1
		[HideInInspector] _CharaSpectatorColor ("SpectatorColor", Vector) = (0,0,0,0)
		[Header(FX Control)] [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 2
		[Enum(Off,0,On,1)] _ZWrite ("ZWrite", Float) = 1
		[Enum(One,1,SrcAlpha,5)] _SourceBlend ("Source Blend Mode", Float) = 1
		[Enum(Zero,0,One,1,OneMinusSrcAlpha,10)] _DestBlend ("Dest Blend Mode", Float) = 0
		_DissolveTex ("Dissolve Map", 2D) = "white" {}
		_DissolveRamp ("Dissolve Ramp", 2D) = "white" {}
		[VectorSliderField(AlphaStrength,0, 1, DissolveStength,0, 2, DissolveRange,0,1,DissolveAmount,0,1.2,120,4)] _Insten ("Alpha(X)+DissolveI(Y)+DissolveS(Z)+(Dissolve Amount)", Vector) = (1,0,1,0)
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;
			float4 _MainTex_ST;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
				float2 uv : TEXCOORD0;
			};

			struct Vertex_Stage_Output
			{
				float2 uv : TEXCOORD0;
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.uv = (input.uv.xy * _MainTex_ST.xy) + _MainTex_ST.zw;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			Texture2D<float4> _MainTex;
			SamplerState sampler_MainTex;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy);
			}

			ENDHLSL
		}
	}
	Fallback "BRMobile/VertexLit"
}