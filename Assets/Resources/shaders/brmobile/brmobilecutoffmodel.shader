Shader "BRMobile/ArtVFX/CutOffModel" {
	Properties {
		[Enum(One,1,SrcAlpha,5)] _SrcFactorA ("SrcFactorA", Float) = 1
		[Enum(Zero,0,One,1,OneMinusSrcAlpha,10)] _DstFactorA ("DstFactorA", Float) = 10
		[Enum(Off,0,On,1)] _ZWrite ("ZWrite", Float) = 0
		[Enum(UnityEngine.Rendering.CullMode)] _CullMode ("Cull Mode", Float) = 2
		[Space(30)] _TintColor ("TintColor1", Vector) = (1,1,1,1)
		_TintColor2 ("TintColor2", Vector) = (1,1,1,1)
		[VectorSliderField(2ColorMix,0,1,Bright,0,5,FlashSpeed,0,10,Inter,0,0.5,80,4)] _Params ("", Vector) = (0,3.5,0,0)
		_MainTex ("Texture", 2D) = "white" {}
		[Header(XClip(X) YClip(Y) ZClip(Z) FlowSpeed(W))] _Params2 ("", Vector) = (0,1,0.5,0)
		[Header(FlowUV)] [Toggle] _FlowUV ("FlowUV", Float) = 0
		_FlowTex ("FlowTex", 2D) = "white" {}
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
}