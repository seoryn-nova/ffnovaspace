Shader "BRMobile/ArtVFX/RibbonTrails" {
	Properties {
		[Header(RenderState)] [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 0
		[Enum(Off,0,On,1)] _ZWrite ("ZWrite", Float) = 0
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _SourceAlpha ("Source", Float) = 5
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _DestAlpha ("Dest", Float) = 10
		[Space(10)] [Header(Main_Texture_Control)] [HDR] _Color ("Color", Vector) = (1,1,1,1)
		_MainTex ("Main Tex", 2D) = "white" {}
		[NoScaleOffset] _FadeTex ("Fade Tex", 2D) = "white" {}
		_UVSpeed ("UVSpeed(XY);Intensity(W)", Vector) = (0,0,0,0)
		[Header(ShiftColor_OnlyInLobby)] _ShiftColorParams ("Shift Color-X:Speed,Y:Repeat;Z:Amount ", Vector) = (0,0,0,0)
		[Space(10)] [Header(Noise_Control)] _NoiseTex ("NoiseTexture(RGB)", 2D) = "white" {}
		_UVSpeed_Noise ("Noise(B-Alpha)Speed(XY) UVSpeed(ZW)", Vector) = (0,0,0,0)
		_Intensity_Noise ("DistortMain(XY) DistortAlpha(Z)", Vector) = (0,0.1,0.02,1)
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
			float4 _Color;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy) * _Color;
			}

			ENDHLSL
		}
	}
}